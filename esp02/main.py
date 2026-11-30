"""Main entry point for ESP02.

Reads ambient temperature and relative humidity from a DHT11 sensor (GPIO 26)
and monitors a magnetic reed switch (GPIO 27 with internal pull-up resistor,
inverted so 1 indicates a closed switch and 0 indicates an open switch).
Transmits the readings once per second as a comma-separated string
('temp,hum,reed') over UART2 (TX: GPIO 17, RX: GPIO 16) to ESP01.
"""

from machine import Pin
import dht
import time
from library.esp32_link import ESP32Link

dht_sensor = dht.DHT11(Pin(26))
reed_switch = Pin(27, Pin.IN, Pin.PULL_UP)

link = ESP32Link(uart_id=2, tx_pin=17, rx_pin=16, baudrate=115200)

while True:
    try:
        dht_sensor.measure()
        temp = dht_sensor.temperature()
        hum = dht_sensor.humidity()

        reed = 1 - reed_switch.value()

        data_string = f"{temp},{hum},{reed}"
        link.send(data_string)

    except OSError:
        pass

    time.sleep(1)
