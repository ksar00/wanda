# main.py (ESP03: Receives MQTT commands from Raspberry Pi for all 4 actuators)
import time
import ujson
import secrets
from library.display import Display
from library.servo import Servo
from library.esp32_link import ESP32Link

# 1. Initialiser lokale aktuatorer (Display + Servo) og UART til ESP04
display = Display()
servo = Servo(pin=25, start_angle=0)
link = ESP32Link(uart_id=2, tx_pin=17, rx_pin=16, baudrate=115200)


# 2. MQTT Callback (Håndterer indkommende beskeder fra Raspberry Pi)
def on_mqtt_message(topic, msg):
    print("Received from Raspberry Pi:", msg)

    try:
        data = ujson.loads(msg.decode("utf-8"))

        # 1. Servo (Lokal PWM)
        if "servo" in data:
            servo.set_angle(data["servo"])

        # 2. Display (Lokal ST7735 LCD)
        if "temp" in data or "hum" in data:
            display.update(temp=data.get("temp"), hum=data.get("hum"))

        # 3. Solenoid (Videresendes via UART til ESP04)
        if "solenoid" in data:
            if data["solenoid"] in ("ON", 1, True):
                link.send("SOLENOID_ON")
                print("[+] Sent SOLENOID_ON to ESP04")
            elif data["solenoid"] in ("OFF", 0, False):
                link.send("SOLENOID_OFF")
                print("[-] Sent SOLENOID_OFF to ESP04")

        # 4. Kølemodul (Videresendes via UART til ESP04)
        if "cooler" in data:
            if data["cooler"] in ("ON", 1, True):
                link.send("COOLER_ON")
                print("[+] Sent COOLER_ON to ESP04")
            elif data["cooler"] in ("OFF", 0, False):
                link.send("COOLER_OFF")
                print("[-] Sent COOLER_OFF to ESP04")

    except Exception as e:
        print("[-] Error parsing MQTT message:", e)


# 3. Abonner på MQTT-topic fra secrets.py
if mqtt is not None:
    mqtt.set_callback(on_mqtt_message)
    mqtt.subscribe(secrets.MQTT_TOPIC)
    print("[+] ESP03 listening for commands on:", secrets.MQTT_TOPIC)

while True:
    if mqtt is not None:
        try:
            mqtt.check_msg()
        except Exception as e:
            print("[-] MQTT check error:", e)

    time.sleep_ms(50)
