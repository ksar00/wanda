# library/servo.py
from machine import Pin, PWM


class Servo:
    def __init__(self, pin=25, freq=50, start_angle=0):
        self.pwm = PWM(Pin(pin), freq=freq)
        self.angle = start_angle
        self.set_angle(start_angle)

    def set_angle(self, angle):
        """Drejer servomotoren til en vinkel mellem 0 og 180 grader."""
        angle = max(0, min(180, int(angle)))
        # Omregner 0-180 grader til 0.5ms - 2.5ms puls (16-bit duty: 1638 til 8192)
        duty = int(1638 + (angle / 180) * (8192 - 1638))
        self.pwm.duty_u16(duty)
        self.angle = angle
        print(f"[+] Servo moved to {self.angle} degrees")
