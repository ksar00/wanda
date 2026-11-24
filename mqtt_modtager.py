"""Modtager data fra ESP32'eren via MQTT og gemmer dem i databasen.

ESP32'eren sender en besked hvert 5. sekund, fx:
    {"uid": "04A1B2C3", "temp": 5.2, "hum": 45.0, "reed": 0}
Værdierne er null, hvis de endnu ikke er målt eller scannet.
"""
import json
import logging
import os
import threading
from pathlib import Path

import paho.mqtt.client as mqtt
from dotenv import load_dotenv

from database.db import get_connection

load_dotenv(Path(__file__).resolve().parent / "database" / ".env")

BROKER = os.getenv("MQTT_BROKER", "192.168.4.4")
PORT = int(os.getenv("MQTT_PORT", "1883"))
USER = os.getenv("MQTT_USER")
PASSWORD = os.getenv("MQTT_PASSWORD")
TOPIC = os.getenv("MQTT_TOPIC", "wanda/test")


def save_measurement(temp, hum, reed):
    with get_connection() as conn:
        conn.execute(
            "INSERT INTO sensordata (temperatur, luftfugtighed, reed) VALUES (%s, %s, %s)",
            (temp, hum, reed),
        )


def handle_message(message, on_scan):
    """Saves the measurement and passes on a chip number, if there is one."""
    try:
        data = json.loads(message)
    except ValueError:
        logging.warning("Invalid MQTT message ignored")
        return

    temp = data.get("temp")
    hum = data.get("hum")
    reed = data.get("reed")

    if temp is not None and hum is not None:
        save_measurement(temp, hum, reed)

    uid = data.get("uid")
    if uid:
        on_scan(str(uid).strip())


def listen(on_scan):
    """Connects to the broker and listens. Runs in its own thread."""
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)

    if USER and PASSWORD:
        client.username_pw_set(USER, PASSWORD)

    def on_connect(client, userdata, flags, reason_code, properties):
        if reason_code.is_failure:
            logging.error("MQTT connection refused: %s", reason_code)
            return
        logging.info("MQTT connected, listening on %s", TOPIC)
        client.subscribe(TOPIC)

    def on_message(client, userdata, msg):
        try:
            handle_message(msg.payload, on_scan)
        except Exception:
            # The thread must not stop because one message failed
            logging.exception("Error while handling MQTT message")

    client.on_connect = on_connect
    client.on_message = on_message

    client.connect_async(BROKER, PORT)
    client.loop_forever(retry_first_connection=True)


def start_mqtt_thread(on_scan):
    """Starts the MQTT thread. on_scan(uid) is called when a chip number arrives."""
    threading.Thread(target=listen, args=(on_scan,), daemon=True).start()