"""High-level wrapper for rendering climate metrics on an ST7735 TFT LCD."""

from machine import Pin, SPI
from library.ST7735 import TFT
from library.sysfont import sysfont


class Display:
    """Manage SPI communication and partial screen updates on an ST7735 LCD.

    Draws a static black background with white labels on startup and updates
    only the numeric value bounding boxes to prevent screen flicker.
    """

    def __init__(self, sck=18, mosi=23, dc=2, rst=4, cs=5, spi_id=2, baudrate=2000000):
        """Configure hardware SPI, initialize the ST7735 panel, and draw static labels.

        Args:
            sck (int): GPIO pin number for SPI clock (SCL). Defaults to 18.
            mosi (int): GPIO pin number for SPI data out (SDA). Defaults to 23.
            dc (int): GPIO pin number for Data/Command selection. Defaults to 2.
            rst (int): GPIO pin number for hardware reset. Defaults to 4.
            cs (int): GPIO pin number for SPI chip select. Defaults to 5.
            spi_id (int): Hardware SPI bus identifier on the ESP32. Defaults to 2.
            baudrate (int): SPI clock frequency in Hz. Defaults to 2000000.
        """
        self.spi = SPI(spi_id, baudrate=baudrate, polarity=0, phase=0, sck=Pin(sck), mosi=Pin(mosi))
        self.tft = TFT(self.spi, aDC=dc, aReset=rst, aCS=cs)
        self.tft.initr()
        self.tft.rgb(True)

        self.temp = None
        self.hum = None

        self.tft.fill(TFT.BLACK)
        self.tft.text((10, 20), "CLIMATE STATUS", TFT.WHITE, sysfont, 1)
        self.tft.text((10, 55), "Temp:", TFT.WHITE, sysfont, 2)
        self.tft.text((10, 95), "Hum:", TFT.WHITE, sysfont, 2)

        self._draw_temp("--")
        self._draw_hum("--")

    def _draw_temp(self, val):
        """Clear the previous temperature readout and render the new value.

        Args:
            val (float | int | str): Temperature value to display in Celsius.
        """
        self.tft.fillrect((70, 55), (90, 20), TFT.BLACK)
        self.tft.text((70, 55), f"{val} C", TFT.WHITE, sysfont, 2)

    def _draw_hum(self, val):
        """Clear the previous humidity readout and render the new percentage.

        Args:
            val (float | int | str): Relative humidity value to display in percent.
        """
        self.tft.fillrect((70, 95), (90, 20), TFT.BLACK)
        self.tft.text((70, 95), f"{val} %", TFT.WHITE, sysfont, 2)

    def update(self, temp=None, hum=None):
        """Update the displayed temperature and/or humidity if values have changed.

        Args:
            temp (float | int | None): New temperature reading in Celsius, or None
                to leave unchanged.
            hum (float | int | None): New humidity reading in percent, or None
                to leave unchanged.
        """
        if temp is not None and temp != self.temp:
            self.temp = temp
            self._draw_temp(self.temp)

        if hum is not None and hum != self.hum:
            self.hum = hum
            self._draw_hum(self.hum)
