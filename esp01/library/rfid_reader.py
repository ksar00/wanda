"""High-level SPI wrapper for reading 13.56 MHz RFID tags with an MFRC522 module."""

from machine import Pin, SPI
import time
from library.mfrc522 import MFRC522


class RFIDReader:
    """Manage SPI initialization and tag detection for an MFRC522 RFID reader.

    Configures hardware reset and chip-select pins, initializes the SPI bus,
    and exposes helper methods to read single RFID tags or poll continuously.
    """

    def __init__(
        self,
        sck=18,
        mosi=23,
        miso=19,
        cs=5,
        rst=22,
        spi_id=2,
        baudrate=2500000,
    ):
        """Initialize the reset pin, SPI bus, and underlying MFRC522 driver.

        Args:
            sck (int): GPIO pin number for SPI clock (SCK). Defaults to 18.
            mosi (int): GPIO pin number for SPI master-out slave-in. Defaults to 23.
            miso (int): GPIO pin number for SPI master-in slave-out. Defaults to 19.
            cs (int): GPIO pin number for SPI chip select (SDA/SS). Defaults to 5.
            rst (int): GPIO pin number for hardware reset (RST). Defaults to 22.
            spi_id (int): Hardware SPI bus identifier on the ESP32. Defaults to 2.
            baudrate (int): SPI clock frequency in Hz. Defaults to 2500000.
        """
        self.rst_pin = Pin(rst, Pin.OUT)
        self.rst_pin.value(1)
        time.sleep_ms(50)

        self.spi = SPI(
            spi_id,
            baudrate=baudrate,
            polarity=0,
            phase=0,
            sck=Pin(sck),
            mosi=Pin(mosi),
            miso=Pin(miso),
        )

        self.cs_pin = Pin(cs, Pin.OUT)
        self.reader = MFRC522(self.spi, self.cs_pin)
        self.last_card = None
        self.scanned_cards = []

    def _format_tag_type(self, tag_type):
        """Convert a raw tag type response into a hexadecimal string.

        Args:
            tag_type (int | bytes | list[int]): Raw ATQA tag type value
                returned by MFRC522.request().

        Returns:
            str: Formatted hexadecimal string (e.g., '0x0004').
        """
        if isinstance(tag_type, int):
            return f"0x{tag_type:04X}"
        return f"0x{tag_type[0]:02X}{tag_type[1]:02X}"

    def read_card(self):
        """Poll for an RFID tag and extract its UID and formatted tag type.

        Sends a REQA/REQIDL request followed by an anti-collision read if a tag
        is present within the antenna field.

        Returns:
            dict | None: A dictionary with keys 'uid' (space-separated uppercase
                hex bytes) and 'tag_type' (hex string), or None if no valid tag
                is detected.
        """
        status, tag_type = self.reader.request(self.reader.REQIDL)

        if status == self.reader.OK:
            status, uid = self.reader.anticoll()

            if status == self.reader.OK:
                return {
                    "uid": " ".join([f"{value:02X}" for value in uid]),
                    "tag_type": self._format_tag_type(tag_type),
                }

        return None

    def scan_forever(self, poll_ms=100, cooldown_s=1):
        """Continuously poll the reader for RFID tags in an infinite loop.

        Args:
            poll_ms (int): Delay in milliseconds between polling attempts.
                Defaults to 100.
            cooldown_s (int | float): Delay in seconds after a successful card
                read to prevent rapid duplicate reads. Defaults to 1.
        """
        while True:
            card = self.read_card()

            if card:
                time.sleep(cooldown_s)

            time.sleep_ms(poll_ms)


if __name__ == "__main__":
    rfid = RFIDReader()
    rfid.scan_forever()
