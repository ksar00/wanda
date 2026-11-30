"""Main entry point for ESP01.

Coordinates RFID tag scanning via SPI, receives environmental sensor readings
(temperature, humidity, and reed switch state) over UART from ESP02, and
publishes JSON payloads to the Raspberry Pi via MQTT.
"""

import time
import ujson
import secrets
from library.rfid_reader import RFIDReader
from library.esp32_link import ESP32Link

rfid = RFIDReader(baudrate=100000)
link = ESP32Link(uart_id=2, tx_pin=17, rx_pin=16, baudrate=115200)

temp = None
hum = None
reed = None

SEND_INTERVAL_MS = 5000
last_check = time.ticks_ms()


def publish_mqtt(data_dict):
    """Encode a dictionary as a UTF-8 JSON payload and publish it via MQTT.

    Args:
        data_dict (dict): Key-value pairs containing sensor metrics and/or
            the scanned RFID card UID to transmit to the Raspberry Pi.
    """
    payload = ujson.dumps(data_dict)

    if mqtt is not None:
        try:
            mqtt.publish(secrets.MQTT_TOPIC, payload.encode("utf-8"))
        except Exception:
            pass


while True:
    sensor2 = link.receive()
    if sensor2 is not None:
        parts = sensor2.split(",")
        if len(parts) == 3:
            try:
                temp = float(parts[0].strip())
                hum = float(parts[1].strip())
                reed = int(parts[2].strip())
            except ValueError:
                pass

    card = rfid.read_card()
    if card is not None:
        uid = card["uid"]
        publish_mqtt({
            "uid": uid,
            "temp": temp,
            "hum": hum,
            "reed": reed
        })
        time.sleep(1.0)

    now = time.ticks_ms()
    if time.ticks_diff(now, last_check) >= SEND_INTERVAL_MS:
        publish_mqtt({
            "temp": temp,
            "hum": hum,
            "reed": reed
        })
        last_check = now

    time.sleep_ms(50)
