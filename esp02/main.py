# main.py (Sensor 2: DHT11 + Reed Switch -> UART hvert sekund)
from machine import Pin
import dht
import time
from library.esp32_link import ESP32Link

# 1. Initialiser sensorer på pin 26 og 27
dht_sensor = dht.DHT11(Pin(26))
reed_switch = Pin(27, Pin.IN, Pin.PULL_UP)

# 2. Initialiser UART-forbindelse til Sensor 1 (RFID-ESP)
link = ESP32Link(uart_id=2, tx_pin=17, rx_pin=16, baudrate=115200)

print("[+] Sensor 2 started: Sending via UART every 1 second...")

while True:
    try:
        # Mål temperatur og luftfugtighed fra DHT11
        dht_sensor.measure()
        temp = dht_sensor.temperature()
        hum = dht_sensor.humidity()

        # Læs reed switch (Med PULL_UP: 1 = lukket, 0 = åben)
        reed = 1 - reed_switch.value()

        # Pak de 3 værdier som kommasepareret tekststreng ("temp,hum,reed")
        data_string = f"{temp},{hum},{reed}"

        # Send over UART til Sensor 1
        link.send(data_string)
        print("Sent via UART:", data_string)

    except OSError as e:
        print("[-] Failed to read DHT11 sensor:", e)

    # Vent 1 sekund før næste måling og afsendelse
    time.sleep(1)
