"""UART communication helper for ESP32 devices."""

from machine import UART, Pin


class ESP32Link:
    """Manage sending and receiving UART messages."""

    def __init__(self, uart_id=2, tx_pin=17, rx_pin=16, baudrate=115200):
        """Initialize the UART connection."""
        self.uart = UART(
            uart_id,
            baudrate=baudrate,
            tx=Pin(tx_pin),
            rx=Pin(rx_pin),
        )

    def send(self, message):
        """Convert a message to text, add a newline, and send it as UTF-8 bytes."""
        text = str(message) + "\n"
        self.uart.write(text.encode("utf-8"))

    def receive(self):
        """Receive and decode the next complete UART message."""
        if self.uart.any():
            raw_data = self.uart.readline()

            if raw_data:
                try:
                    return raw_data.decode("utf-8").strip()
                except UnicodeError:
                    return None

        return None
