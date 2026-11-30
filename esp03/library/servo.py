"""PWM driver wrapper for standard hobby servo motors on the ESP32."""

from machine import Pin, PWM


class Servo:
    """Control angular positioning of a 50 Hz PWM servo motor (e.g., MG90S/SG90)."""

    def __init__(self, pin=22, freq=50, start_angle=0):
        """Initialize PWM output on the target pin and move to the initial angle.

        Args:
            pin (int): GPIO pin connected to the servo signal wire. Defaults to 22.
            freq (int): PWM frequency in Hz. Standard servos use 50 Hz.
            start_angle (int): Initial resting angle in degrees (0-180). Defaults to 0.
        """
        self.pwm = PWM(Pin(pin), freq=freq)
        self.angle = start_angle
        self.set_angle(start_angle)

    def set_angle(self, angle):
        """Rotate the servo horn to a specified angle within the 0-180 degree range.

        Maps 0-180 degrees linearly to a 0.5 ms - 2.5 ms pulse width using 16-bit
        duty cycle resolution (1638 to 8192 at 50 Hz).

        Args:
            angle (int | float): Target angle in degrees; clamped to.
        """
        angle = max(0, min(180, int(angle)))
        duty = int(1638 + (angle / 180) * (8192 - 1638))
        self.pwm.duty_u16(duty)
        self.angle = angle
