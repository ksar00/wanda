from machine import Pin, SPI
import time
from library.mfrc522 import MFRC522


class RFIDReader:
    """Detect RFID cards using an MFRC522 reader."""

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
        """Initialize the reset pin, SPI bus, and MFRC522 reader."""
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
        """Format the tag type as a hexadecimal string."""
        if isinstance(tag_type, int):
            return f"0x{tag_type:04X}"
        return f"0x{tag_type[0]:02X}{tag_type[1]:02X}"

    def read_card(self):
        """Read one card and return its UID and tag type, or None if absent."""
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
        """Poll continuously for cards without writing to standard output."""
        while True:
            card = self.read_card()

            if card:
                time.sleep(cooldown_s)

            time.sleep_ms(poll_ms)


if __name__ == "__main__":
    rfid = RFIDReader()
    rfid.scan_forever()
