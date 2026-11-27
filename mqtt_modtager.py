"""MQTT on the Raspberry Pi.

Receives data from the ESP32 (measurements and RFID) and saves it in the database.
Also sends commands to ESP03 (solenoid, cooler, servo).
"""

import json
import logging
import os
import re
import threading
from pathlib import Path

import paho.mqtt.client as mqtt
import paho.mqtt.publish as publish
from dotenv import load_dotenv

from database.db import get_connection

load_dotenv(Path(__file__).resolve().parent / "database" / ".env")

BROKER = os.getenv("MQTT_BROKER", "127.0.0.1")  # Pi'en er selv brokeren
PORT = int(os.getenv("MQTT_PORT", "1883"))
USER = os.getenv("MQTT_USER")
PASSWORD = os.getenv("MQTT_PASSWORD")
TOPIC = os.getenv("MQTT_TOPIC", "wanda/test")

# Skal være samme topic som ESP03 har i secrets.MQTT_TOPIC
COMMAND_TOPIC = os.getenv("MQTT_COMMAND_TOPIC", "wanda/test")

# Vent flap (servo): ON (open) above 45 % humidity, OFF (closed) at 45 % or below.
# The angles for ON and OFF are set on ESP03.
MAX_HUMIDITY = 45  # same limit as MAX_HUMIDITY in app.py

# Cooler: keeps the temperature between 2 and 8 degrees.
# It starts above MAX_TEMP and stops at COOLER_OFF_BELOW, well above 2 degrees,
# so the cabinet does not get too cold.
MAX_TEMP = 8  # same limit as MAX_TEMP in app.py
COOLER_OFF_BELOW = 5

# Et gyldigt chipnummer: 4-30 tegn med hex-cifre, mellemrum, kolon eller bindestreg
# (fx "04 A1 B2 C3" eller "04:A1:B2:C3"). Ret den, hvis ESP01 sender et andet format.
UID_PATTERN = re.compile(r"^[0-9A-Fa-f :\-]{4,30}$")

# Danish names used in the log messages (the commands themselves are unchanged)
DISPLAY_NAMES = {"cooler": "kølelement", "solenoid": "solenoide", "servo": "ventilationsklap"}

# Current state. None = unknown until the first measurement.
# Only the MQTT thread uses them, so no Lock is needed.
flap_is_open = None
cooler_is_on = None


def save_measurement(temp, hum, reed):
    """Save a measurement in the table sensordata."""
    with get_connection() as conn:
        conn.execute(
            "INSERT INTO sensordata (temperatur, luftfugtighed, reed) "
            "VALUES (%s, %s, %s)",
            (temp, hum, reed),
        )


def save_actuator(name, value, user_id=None):
    """Save an actuator command (solenoid, cooler or servo) in aktuator_log."""
    with get_connection() as conn:
        conn.execute(
            "INSERT INTO aktuator_log (aktuator, vaerdi, bruger_id) "
            "VALUES (%s, %s, %s)",
            (name, str(value), user_id),
        )


def send_command(user_id=None, **commands):
    """Send commands to ESP03 and save them in aktuator_log.

    Examples:
        send_command(solenoid="ON", user_id=bruger_id)  # open the cabinet
        send_command(cooler="ON")                       # switch the cooler on
        send_command(servo="ON")                        # open the vent flap
    """
    publish.single(
        COMMAND_TOPIC,
        json.dumps(commands),
        hostname=BROKER,
        port=PORT,
        auth={"username": USER, "password": PASSWORD},
    )
    for name, value in commands.items():
        logging.info("Sendt til ESP03: %s %s", DISPLAY_NAMES.get(name, name), value)
        try:
            save_actuator(name, value, user_id)
        except Exception:
            logging.exception("Kunne ikke gemme %s i aktuator_log", name)


def control_flap(hum):
    """Open the vent flap (servo ON) above MAX_HUMIDITY, close it (OFF) otherwise.

    A command is only sent when the state changes, so ESP03 and
    aktuator_log are not flooded every 5 seconds.
    """
    global flap_is_open

    want_open = hum > MAX_HUMIDITY

    if want_open == flap_is_open:
        return

    send_command(servo="ON" if want_open else "OFF")
    flap_is_open = want_open
    logging.info("Ventilationsklap %s (fugt=%s)", "åben" if want_open else "lukket", hum)


def control_cooler(temp):
    """Switch the cooler on above MAX_TEMP and off below COOLER_OFF_BELOW.

    Between the two limits the cooler keeps its state (hysteresis), so it
    does not switch on and off all the time. A command is only sent when
    the state changes.
    """
    global cooler_is_on

    if cooler_is_on:
        want_on = temp >= COOLER_OFF_BELOW  # keep cooling until cold enough
    else:
        want_on = temp > MAX_TEMP

    if want_on == cooler_is_on:
        return

    send_command(cooler="ON" if want_on else "OFF")
    cooler_is_on = want_on
    logging.info("Kølelement %s (temp=%s)", "tændt" if want_on else "slukket", temp)


def handle_message(message, on_scan):
    """Handle a message from the ESP32.

    The message is JSON, e.g. {"temp": 5.1, "hum": 40, "reed": 0, "uid": "04 A1 B2 C3"}.
    on_scan is called with the chip number, if there is one.
    """
    data = json.loads(message)

    temp = data.get("temp")
    hum = data.get("hum")
    reed = data.get("reed")

    if temp is not None and hum is not None:
        save_measurement(temp, hum, reed)
        logging.info("Måling gemt: temp=%s hum=%s reed=%s", temp, hum, reed)
        control_flap(hum)
        control_cooler(temp)

    uid = data.get("uid")
    if uid:
        uid = str(uid).strip()
        if UID_PATTERN.match(uid):
            on_scan(uid)
        else:
            logging.warning("Ugyldigt chipnummer ignoreret: %r", uid)


def listen(on_scan):
    """Connect to the broker and listen forever. Runs in its own thread."""
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    client.username_pw_set(USER, PASSWORD)

    def on_connect(client, userdata, flags, reason_code, properties):
        client.subscribe(TOPIC)
        logging.info("MQTT forbundet, lytter på %s", TOPIC)

    def on_message(client, userdata, msg):
        try:
            handle_message(msg.payload.decode("utf-8"), on_scan)
        except Exception:
            logging.exception("Fejl i MQTT-besked")

    client.on_connect = on_connect
    client.on_message = on_message

    client.connect_async(BROKER, PORT)
    client.loop_forever(retry_first_connection=True)


def start_mqtt_thread(on_scan):
    """Start the MQTT listener in a background (daemon) thread."""
    threading.Thread(target=listen, args=(on_scan,), daemon=True).start()
