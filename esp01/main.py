# main.py
import time
import ujson
import secrets
from library.rfid_reader import RFIDReader
from library.esp32_link import ESP32Link

rfid = RFIDReader()
link = ESP32Link(uart_id=2, tx_pin=17, rx_pin=16, baudrate=115200)

uid = None
temp = None
hum = None
reed = None

SEND_INTERVAL_MS = 5000  # 5 seconds (5,000 milliseconds)
last_check = time.ticks_ms()

print("[+] main.py started: Sending every 5 seconds...")

while True:
    # --- STEP 1: Receive UART (temp, hum, reed) ---
    sensor2 = link.modtag()
    if sensor2 is not None:
        parts = sensor2.split(",")
        if len(parts) == 3:
            try:
                temp = float(parts[0].strip())
                hum = float(parts[1].strip())
                reed = int(parts[2].strip())
                print(f"Received UART -> Temp: {temp}, Hum: {hum}, Reed: {reed}")
            except ValueError:
                print("[-] Invalid numbers on UART:", sensor2)

    # --- STEP 2: Read RFID ---
    card = rfid.read_card()
    if card is not None:
        uid = card["uid"]
        print("Scanned RFID UID:", uid)
        time.sleep(0.5)

    # --- STEP 3: Send every 5 seconds ---
    now = time.ticks_ms()
    if time.ticks_diff(now, last_check) >= SEND_INTERVAL_MS:
        json_data = {
            "uid": uid,
            "temp": temp,
            "hum": hum,
            "reed": reed
        }

        payload = ujson.dumps(json_data)

        if mqtt is not None:
            try:
                mqtt.publish(secrets.MQTT_TOPIC, payload.encode("utf-8"))
                print("[+] Sent to Raspberry Pi:", payload)
            except Exception as e:
                print("[-] Error sending to MQTT:", e)

        last_check = now

    time.sleep_ms(50)
