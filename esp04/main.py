"""Main entry point for ESP04.

Listens for newline-delimited actuator commands sent over UART from ESP03 and
switches the digital output pins driving the solenoid lock (GPIO 26) and the
Peltier cooling module (GPIO 27).
"""

from machine import Pin
import time
from library.esp32_link import ESP32Link

SOLENOID_PIN = 26
COOLER_PIN = 27

solenoid = Pin(SOLENOID_PIN, Pin.OUT)
cooler = Pin(COOLER_PIN, Pin.OUT)
solenoid.off()
cooler.off()

link = ESP32Link(uart_id=2, tx_pin=17, rx_pin=16, baudrate=115200)

while True:
    raw_msg = link.receive()

    if raw_msg is not None:
        for line in raw_msg.splitlines():
            cmd = line.strip().upper()
            if not cmd:
                continue

            if cmd == "SOLENOID_ON":
                solenoid.on()
            elif cmd == "SOLENOID_OFF":
                solenoid.off()
            elif cmd == "COOLER_ON":
                cooler.on()
            elif cmd == "COOLER_OFF":
                cooler.off()

    time.sleep_ms(20)
