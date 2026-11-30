"""Boot script for ESP32 devices.

Handles Wi-Fi connection, automated captive-portal login on the 'EK-PUBLIC'
network, device reset on connection failure, and initialization of the global
MQTT client instance used by main.py.

Credits & License:
    The Wi-Fi connection and EK-PUBLIC captive-portal login logic is adapted
    from boot.py by Kevin Lindemark Holm (Copyright 2024 Kevin Lindemark):
    https://github.com/EK-IT-TEKNOLOG/ThingsBoard_RPC_Micropython/blob/main/boot.py
    Licensed under the GNU General Public License v2.0 (GPL-2.0).
"""

import gc
gc.collect()
import network
from machine import reset
from time import ticks_ms
import secrets
import requests
import socket
from umqtt.simple import MQTTClient

ssid = secrets.SSID
password = secrets.PASSWORD


def do_connect():
    """Activate station mode and connect the ESP32 to the configured Wi-Fi network.

    Waits up to 10 seconds for a connection before timing out. Resets the
    microcontroller if an unexpected network exception occurs.

    Adapted from Kevin Lindemark Holm (EK-IT-TEKNOLOG).

    Returns:
        network.WLAN: The configured WLAN station interface instance.
    """
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)
    try:
        if not wlan.isconnected():
            wlan.connect(ssid, password)
            start = ticks_ms()
            while not wlan.isconnected():
                if ticks_ms() - start > 10000:
                    break
    except Exception:
        reset()
    return wlan


wlan = do_connect()

if ssid == 'EK-PUBLIC' and wlan.isconnected():
    req = '''POST /index.php?zone=guest HTTP/1.1
Host: 192.168.200.1:8002
User-Agent: curl/8.21.0
Accept: */*
Content-Length: 12
Content-Type: application/x-www-form-urlencoded

accept=Login
'''
    addr_info = socket.getaddrinfo('192.168.200.1', 8002)
    addr = addr_info[0][-1]

    sock = socket.socket()
    sock.connect(addr)
    req_text = req.replace('\n', '\r\n')
    sock.send(req_text.encode('utf-8'))
    while True:
        data = sock.recv(1024)
        if not data:
            break
    sock.close()
    gc.collect()

    requests.get('https://ek.dk')
    gc.collect()
elif not wlan.isconnected():
    reset()


def connect_mqtt():
    """Instantiate and connect an MQTT client using credentials from secrets.py.

    Returns:
        MQTTClient | None: A connected MQTTClient instance if successful, or
            None if the broker connection fails.
    """
    try:
        client = MQTTClient(
            client_id=secrets.MQTT_CLIENT_ID,
            server=secrets.MQTT_BROKER,
            port=secrets.MQTT_PORT,
            user=secrets.MQTT_USER,
            password=secrets.MQTT_PASS
        )
        client.connect()
        return client
    except Exception:
        return None


mqtt = connect_mqtt()
gc.collect()
