# library/display.py
from machine import Pin, SPI
from library.st7735 import TFT
from library.sysfont import sysfont


class Display:
    def __init__(self, sck=18, mosi=23, dc=2, rst=4, cs=5, spi_id=2, baudrate=20000000):
        self.spi = SPI(spi_id, baudrate=baudrate, polarity=0, phase=0, sck=Pin(sck), mosi=Pin(mosi))
        self.tft = TFT(self.spi, aDC=dc, aReset=rst, aCS=cs)
        self.tft.initr()
        self.tft.rgb(True)
        self.tft.fill(TFT.BLACK)

        self.temp = "--"
        self.hum = "--"
        self.render()

    def update(self, temp=None, hum=None):
        """Opdaterer temperatur og/eller fugtighed og gentegner skærmen."""
        if temp is not None:
            self.temp = temp
        if hum is not None:
            self.hum = hum
        self.render()

    def render(self):
        """Tegner sort baggrund og hvid tekst på skærmen."""
        self.tft.fill(TFT.BLACK)
        self.tft.text((10, 20), "CLIMATE STATUS", TFT.WHITE, sysfont, 1)
        self.tft.text((10, 55), f"Temp: {self.temp} C", TFT.WHITE, sysfont, 2)
        self.tft.text((10, 95), f"Hum:  {self.hum} %", TFT.WHITE, sysfont, 2)
        print(f"[+] Display updated -> Temp: {self.temp}, Hum: {self.hum}")
