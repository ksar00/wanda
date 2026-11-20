from machine import UART, Pin

class ESP32Link:
    def __init__(self, uart_id=2, tx_pin=17, rx_pin=16, baudrate=115200):
        # Initialiserer UART-forbindelsen
        self.uart = UART(uart_id, baudrate=baudrate, tx=Pin(tx_pin), rx=Pin(rx_pin))

    def send(self, besked):
        # Konverterer alt til tekst, tilføjer linjeskift og sender som bytes
        tekst = str(besked) + "\n"
        self.uart.write(tekst.encode('utf-8'))

    def modtag(self):
        # Tjekker om der ligger data klar i bufferen
        if self.uart.any():
            raw_data = self.uart.readline()
            if raw_data:
                try:
                    return raw_data.decode('utf-8').strip()
                except UnicodeError:
                    # Returnerer None hvis de første bytes ved opstart er støj
                    return None
        return None
