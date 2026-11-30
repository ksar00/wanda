# -*- coding: utf-8 -*-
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
    """Connect the device to the configured Wi-Fi network."""
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)
    try:
        if not wlan.isconnected():
            wlan.connect(ssid, password)
            start = ticks_ms()
            while not wlan.isconnected():
                if ticks_ms() - start > 10000:
                    break
    except Exception as error:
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
    """Connect to the configured MQTT broker and return the MQTT client."""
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
    except Exception as error:
        return None


mqtt = connect_mqtt()
gc.collect()
