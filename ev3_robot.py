"""Die Hardware des Roboters: Motoren (Gesten) und Lautsprecher (Sounds).

Anpassen an den eigenen Roboter: Ports und die Tabellen GESTURES / SOUNDS.
Fehlt ein Motor, wird die Geste einfach übersprungen - der Sound läuft trotzdem.
"""

from pybricks.ev3devices import Motor
from pybricks.parameters import Port, Stop
from pybricks.tools import wait

from performance import Gesture, Sound

LEFT_MOTOR_PORT = Port.B
RIGHT_MOTOR_PORT = Port.C

# Gesten als Abfolge von Schritten: (Grad links, Grad rechts, Tempo in Grad/s).
GESTURES = {
    Gesture.NONE: (),
    Gesture.LUNGE: ((540, 540, 700), (-540, -540, 400)),
    Gesture.SPIN: ((720, -720, 800), (-720, 720, 800)),
    Gesture.SHAKE: ((90, -90, 600), (-180, 180, 600), (180, -180, 600), (-90, 90, 600)),
    Gesture.BOW: ((-120, -120, 200), (120, 120, 200)),
}

# Sounds als Abfolge von Tönen: (Frequenz in Hz, Dauer in ms).
SOUNDS = {
    Sound.NONE: (),
    Sound.CRASH: ((220, 60), (110, 140)),
    Sound.WHIRR: ((300, 60), (400, 60), (500, 60), (600, 60), (700, 60)),
    Sound.SIREN: ((700, 150), (500, 150), (700, 150), (500, 150)),
    Sound.LASER: ((1500, 40), (1200, 40), (900, 40), (600, 40), (300, 80)),
    Sound.REPAIR: ((400, 100), (500, 100), (600, 100), (800, 200)),
    Sound.VICTORY: ((523, 150), (659, 150), (784, 150), (1046, 400)),
    Sound.DEFEAT: ((400, 250), (300, 250), (200, 500)),
}

_SETTLE_MS = 50  # Reserve, bis ein Motor wirklich steht


class Ev3Robot:
    def __init__(self, ev3):
        self._speaker = ev3.speaker
        self._left = _connect_motor(LEFT_MOTOR_PORT)
        self._right = _connect_motor(RIGHT_MOTOR_PORT)

    def perform(self, gesture, sound):
        """Spielt Geste und Sound gleichzeitig ab (der Sound läuft zum ersten Schritt)."""
        steps = GESTURES[gesture]
        tones = SOUNDS[sound]
        if steps:
            self._start_step(steps[0])
            self._play_tones(tones)
            wait(max(0, _step_duration_ms(steps[0]) - _tones_duration_ms(tones)))
            for step in steps[1:]:
                self._start_step(step)
                wait(_step_duration_ms(step))
        else:
            self._play_tones(tones)
        self._release_motors()

    def play_sound(self, sound):
        self._play_tones(SOUNDS[sound])

    def _start_step(self, step):
        left_degrees, right_degrees, speed = step
        if self._left is not None:
            self._left.run_angle(speed, left_degrees, then=Stop.HOLD, wait=False)
        if self._right is not None:
            self._right.run_angle(speed, right_degrees, then=Stop.HOLD, wait=False)

    def _play_tones(self, tones):
        for frequency, duration in tones:  # beep() blockiert für die Tondauer
            self._speaker.beep(frequency, duration)

    def _release_motors(self):
        for motor in (self._left, self._right):
            if motor is not None:
                motor.stop()


def _connect_motor(port):
    try:
        return Motor(port)
    except OSError:  # an diesem Port hängt kein Motor
        return None


def _step_duration_ms(step):
    left_degrees, right_degrees, speed = step
    return max(abs(left_degrees), abs(right_degrees)) * 1000 // speed + _SETTLE_MS


def _tones_duration_ms(tones):
    return sum(duration for _, duration in tones)
