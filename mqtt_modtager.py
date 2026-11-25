"""MQTT på Raspberry Pi'en.

Modtager data fra ESP32'eren (måling og RFID) og gemmer dem i databasen.
Sender også kommandoer til ESP03 (solenoid, cooler, servo).
"""

import json
import logging
import os
import threading
from pathlib import Path

import paho.mqtt.client as mqtt
import paho.mqtt.publish as publish
from dotenv import load_dotenv

from database.db import get_connection

load_dotenv(Path(__file__).resolve().parent / "database" / ".env")

BROKER = os.getenv("MQTT_BROKER", "192.168.4.4")  
PORT = int(os.getenv("MQTT_PORT", "1883"))
USER = os.getenv("MQTT_USER")
PASSWORD = os.getenv("MQTT_PASSWORD")
TOPIC = os.getenv("MQTT_TOPIC", "wanda/test")

COMMAND_TOPIC = os.getenv("MQTT_COMMAND_TOPIC", "wanda/test")


def save_measurement(temp, hum, reed):
    """Gem en måling i tabellen sensordata."""
    with get_connection() as conn:
        conn.execute(
            "INSERT INTO sensordata (temperatur, luftfugtighed, reed) "
            "VALUES (%s, %s, %s)",
            (temp, hum, reed),
        )


def save_actuator(name, value, user_id=None):
    """Gem en aktuator-kommando (cooler eller servo) i aktuator_log."""
    with get_connection() as conn:
        conn.execute(
            "INSERT INTO aktuator_log (aktuator, vaerdi, bruger_id) "
            "VALUES (%s, %s, %s)",
            (name, str(value), user_id),
        )


def send_command(user_id=None, **commands):
    """Send kommandoer til ESP03 og gem cooler/servo i databasen.

    Eksempler:
        send_command(solenoid="ON", user_id=3)
        send_command(cooler="ON")
        send_command(servo=90)
    """
    publish.single(
        COMMAND_TOPIC,
        json.dumps(commands),
        hostname=BROKER,
        port=PORT,
        auth={"username": USER, "password": PASSWORD},
    )
    for name, value in commands.items():
        if name != "solenoid":  # åbninger ligger allerede i adgangslog
            save_actuator(name, value, user_id)


def handle_message(message, on_scan):
    """Behandl en besked fra ESP32'eren.

    Beskeden er JSON, fx {"temp": 5.1, "hum": 40, "reed": 0, "uid": "04 A1 B2 C3"}.
    on_scan kaldes med chipnummeret, hvis der er et.
    """
    data = json.loads(message)

    temp = data.get("temp")
    hum = data.get("hum")
    reed = data.get("reed")

    if temp is not None and hum is not None:
        save_measurement(temp, hum, reed)
        logging.info("Måling gemt: temp=%s hum=%s reed=%s", temp, hum, reed)

    uid = data.get("uid")
    if uid:
        on_scan(str(uid).strip())


def listen(on_scan):
    """Forbind til brokeren og lyt for evigt. Kører i sin egen tråd."""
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
    """Start MQTT-lytteren i en baggrundstråd (daemon)."""
    threading.Thread(target=listen, args=(on_scan,), daemon=True).start()