"""UART serial communication helper for inter-ESP32 messaging in MicroPython."""

from machine import UART, Pin


class ESP32Link:
    """Manage newline-delimited UTF-8 serial communication over hardware UART.

    Wraps MicroPython's `machine.UART` interface to transmit and receive
    line-based string messages between two ESP32 microcontrollers.
    """

    def __init__(self, uart_id=2, tx_pin=17, rx_pin=16, baudrate=115200):
        """Initialize the hardware UART peripheral with the specified pins and baudrate.

        Args:
            uart_id (int): Hardware UART bus identifier on the ESP32. Defaults to 2.
            tx_pin (int): GPIO pin number used for UART transmit (TX). Defaults to 17.
            rx_pin (int): GPIO pin number used for UART receive (RX). Defaults to 16.
            baudrate (int): Serial communication speed in bits per second. Defaults to 115200.
        """
        self.uart = UART(
            uart_id,
            baudrate=baudrate,
            tx=Pin(tx_pin),
            rx=Pin(rx_pin),
        )

    def send(self, message):
        """Format a message with a trailing newline and transmit it over UART.

        Args:
            message (Any): Data to convert to a string and send as UTF-8 bytes.
        """
        text = str(message) + "\n"
        self.uart.write(text.encode("utf-8"))

    def receive(self):
        """Read and decode the next available newline-terminated UART message.

        Returns:
            str | None: The decoded and whitespace-stripped message string if a
                complete line is available and valid UTF-8, or None otherwise.
        """
        if self.uart.any():
            raw_data = self.uart.readline()

            if raw_data:
                try:
                    return raw_data.decode("utf-8").strip()
                except UnicodeError:
                    return None

        return None
