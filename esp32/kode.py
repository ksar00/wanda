'''
import network
import time
from umqtt.simple import MQTTClient

# Wi-Fi
SSID = "DIT_WIFI_NAVN"
PASSWORD = "DIT_WIFI_PASSWORD"

# MQTT
MQTT_SERVER = "192.168.137.66"
MQTT_PORT = 1883
MQTT_USER = "wanda_esp32"
MQTT_PASSWORD = "DIN_MQTT_ADGANGSKODE"

# Forbind til Wi-Fi
wifi = network.WLAN(network.STA_IF)
wifi.active(True)
wifi.connect(SSID, PASSWORD)

while not wifi.isconnected():
    time.sleep(1)

print("Wi-Fi forbundet")

# Forbind til MQTT
client = MQTTClient(
    client_id="esp32_wanda",
    server=MQTT_SERVER,
    port=MQTT_PORT,
    user=MQTT_USER,
    password=MQTT_PASSWORD
)

client.connect()
print("MQTT forbundet")

# Send testbesked
client.publish(b"wanda/test", b"ESP32 er forbundet!")
print("Testbesked sendt")

client.disconnect()

'''