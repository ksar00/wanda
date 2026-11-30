"""Main entry point for ESP03.

Subscribes to MQTT commands from the Raspberry Pi to control the local SG90/MG90S
servo motor and ST7735 TFT climate display, while forwarding solenoid and
Peltier cooler commands over UART to ESP04.
"""

import time
import ujson
import secrets
from library.servo import Servo
from library.display import Display
from library.esp32_link import ESP32Link

servo = Servo(pin=22, start_angle=0)
display = Display()
link = ESP32Link(uart_id=2, tx_pin=17, rx_pin=16, baudrate=115200)


def on_mqtt_message(topic, msg):
    """Parse incoming MQTT JSON commands and dispatch actions to actuators.

    Args:
        topic (bytes): The MQTT topic on which the message was received.
        msg (bytes): UTF-8 encoded JSON payload containing optional keys
            ('servo', 'temp', 'hum', 'solenoid', 'cooler').
    """
    try:
        data = ujson.loads(msg.decode("utf-8"))

        if "servo" in data:
            val = data["servo"]
            if isinstance(val, str):
                val = val.strip().upper()

            if val in ("ON", "1", 1, True):
                servo.set_angle(45)
            elif val in ("OFF", "0", 0, False):
                servo.set_angle(0)

        if "temp" in data or "hum" in data:
            display.update(temp=data.get("temp"), hum=data.get("hum"))

        if "solenoid" in data:
            val = data["solenoid"]
            if isinstance(val, str):
                val = val.strip().upper()

            if val in ("ON", "1", 1, True):
                link.send("SOLENOID_ON")
            elif val in ("OFF", "0", 0, False):
                link.send("SOLENOID_OFF")

        if "cooler" in data:
            val = data["cooler"]
            if isinstance(val, str):
                val = val.strip().upper()

            if val in ("ON", "1", 1, True):
                link.send("COOLER_ON")
            elif val in ("OFF", "0", 0, False):
                link.send("COOLER_OFF")

    except Exception:
        pass


if mqtt is not None:
    mqtt.set_callback(on_mqtt_message)
    mqtt.subscribe(secrets.MQTT_TOPIC)

while True:
    if mqtt is not None:
        try:
            mqtt.check_msg()
        except Exception:
            pass

    time.sleep_ms(50)
