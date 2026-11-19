from machine import Pin, SPI
import time
from library.mfrc522 import MFRC522


class RFIDReader:
    def __init__(self, sck=18, mosi=23, miso=19, cs=5, rst=22, spi_id=2, baudrate=2500000):
        # 1. Manually pull the RST pin HIGH to enable the RC522 chip
        self.rst_pin = Pin(rst, Pin.OUT)
        self.rst_pin.value(1)
        
        time.sleep_ms(50)  # Give the chip a moment to boot up

        # 2. Initialize Hardware SPI
        self.spi = SPI(
            spi_id,
            baudrate=baudrate,
            polarity=0,
            phase=0,
            sck=Pin(sck),
            mosi=Pin(mosi),
            miso=Pin(miso)
        )

        # 3. Define CS (SDA) pin
        self.cs_pin = Pin(cs, Pin.OUT)

        # 4. Create the MFRC522 driver instance
        self.reader = MFRC522(self.spi, self.cs_pin)
        
        self.last_card = None
        self.scanned_cards = []


    def _format_tag_type(self, tag_type):
        """Formats the tag type into a hex string regardless of library return type."""
        if isinstance(tag_type, int):
            return f"0x{tag_type:04X}"
        return f"0x{tag_type[0]:02X}{tag_type[1]:02X}"

    def read_card(self):
        """
        Checks for a card once.
        Returns a dictionary with 'uid' and 'tag_type' if detected, otherwise None.
        """
        (status, tag_type) = self.reader.request(self.reader.REQIDL)

        if status == self.reader.OK:
            (status, uid) = self.reader.anticoll()

            if status == self.reader.OK:
                return {
                    "uid": " ".join([f"{x:02X}" for x in uid]),
                    "tag_type": self._format_tag_type(tag_type)
                }
        return None

    def scan_forever(self, poll_ms=100, cooldown_s=1):
        """Continuously polls for cards and prints their details to the console."""
        print("Place your RFID card/tag near the reader...")

        while True:
            card = self.read_card()

            if card:
                print("Card detected!")
                print(f"Tag Type: {card['tag_type']}")
                print(f"Card UID: {card['uid']}")
                print("-" * 30)
                time.sleep(cooldown_s)

            time.sleep_ms(poll_ms)


# --- Example Usage ---
if __name__ == "__main__":
    # Uses your exact default pins (SCK=18, MOSI=23, MISO=19, CS=5, RST=22)
    rfid = RFIDReader()
    rfid.scan_forever()
