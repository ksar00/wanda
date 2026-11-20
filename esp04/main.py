# main.py (ESP04: Controls Solenoid and Cooler via UART from ESP03)
from machine import Pin
import time
from library.esp32_link import ESP32Link

# --- PIN CONFIGURATION ---
SOLENOID_PIN = 26
COOLER_PIN = 27

# Initialize pins and make sure both are off at startup
solenoid = Pin(SOLENOID_PIN, Pin.OUT)
cooler = Pin(COOLER_PIN, Pin.OUT)
solenoid.off()
cooler.off()

# Initialize UART connection to ESP03
link = ESP32Link(uart_id=2, tx_pin=17, rx_pin=16, baudrate=115200)

print("[+] ESP04 started: Waiting for commands from ESP03...")

while True:
    aktuator1 = link.modtag()

    if aktuator1 is not None:
        print("Received from ESP03:", aktuator1)

        # --- Solenoid Control ---
        if aktuator1 == "SOLENOID_ON":
            solenoid.on()
            print("[+] Solenoid: ON")
        elif aktuator1 == "SOLENOID_OFF":
            solenoid.off()
            print("[-] Solenoid: OFF")

        # --- Cooler Control ---
        elif aktuator1 == "COOLER_ON":
            cooler.on()
            print("[+] Cooler: ON")
        elif aktuator1 == "COOLER_OFF":
            cooler.off()
            print("[-] Cooler: OFF")

        else:
            print("[?] Unknown command:", aktuator1)

    time.sleep_ms(20)
