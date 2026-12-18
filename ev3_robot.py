"""Die Hardware des Roboters: Fahrwerk, Farbsensor, Gesten und Lautsprecher.

Anpassen an den eigenen Roboter: die Konstanten direkt unten und die Tabellen
GESTURES / SOUNDS. Fehlt ein Gerät, wird die Funktion einfach übersprungen:
ohne Motoren gibt es nur Sounds, ohne Farbsensor fährt der Roboter "blind"
die Solldistanz.

Fahren auf dem Spielfeld: Der Roboter startet in der Feldmitte und fährt
geradeaus, bis der Farbsensor das schwarze Klebeband sieht und danach wieder
verlässt. Von dieser Bandkante aus fährt er ein festes Stück bis zur nächsten
Feldmitte. So summieren sich Fahrfehler nicht über mehrere Felder auf.
"""

from pybricks.ev3devices import ColorSensor, Motor
from pybricks.parameters import Port, Stop
from pybricks.robotics import DriveBase
from pybricks.tools import wait

from config import TAPE_WIDTH_CM
from performance import Gesture, Sound

# --- Anschlüsse und Maße des Roboters (an den eigenen Bau anpassen!) ---
LEFT_MOTOR_PORT = Port.B
RIGHT_MOTOR_PORT = Port.C
COLOR_SENSOR_PORT = Port.S3
WHEEL_DIAMETER_MM = 56
AXLE_TRACK_MM = 114       # Abstand der Radmitten
SENSOR_OFFSET_MM = 80     # Abstand des Farbsensors vor der Radachse
TAPE_REFLECTION_MAX = 20  # Reflexion in %: darunter gilt der Boden als schwarzes Band
DRIVE_SPEED_MM_S = 120

TAPE_WIDTH_MM = TAPE_WIDTH_CM * 10
_POLL_MS = 10

# Gesten als Abfolge von Schritten: (Grad links, Grad rechts, Tempo in Grad/s).
GESTURES = {
    Gesture.NONE: (),
    Gesture.LUNGE: ((360, 360, 700), (-360, -360, 400)),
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
        self._left = _connect(Motor, LEFT_MOTOR_PORT)
        self._right = _connect(Motor, RIGHT_MOTOR_PORT)
        self._sensor = _connect(ColorSensor, COLOR_SENSOR_PORT)
        self._drive = None
        if self._left is not None and self._right is not None:
            self._drive = DriveBase(self._left, self._right, WHEEL_DIAMETER_MM, AXLE_TRACK_MM)

    # --- Laufen -----------------------------------------------------------

    def walk(self, legs):
        """Fährt Feld für Feld: je [Drehwinkel in Grad, Abstand zur nächsten Feldmitte in mm]."""
        for degrees, pitch_mm in legs:
            self.turn(degrees)
            self._drive_one_field(pitch_mm)

    def turn(self, degrees):
        if self._drive is not None and degrees:
            self._drive.turn(degrees)

    def _drive_one_field(self, pitch_mm):
        if self._drive is None:
            return
        if self._sensor is None:
            self._drive.straight(pitch_mm)  # blind: nur die Solldistanz
            return
        self._drive.drive(DRIVE_SPEED_MM_S, 0)
        found_tape = self._drive_until(on_tape=True, limit_mm=pitch_mm)
        left_tape = found_tape and self._drive_until(on_tape=False, limit_mm=2 * TAPE_WIDTH_MM)
        self._drive.stop()  # stop() nimmt in Pybricks keinen Parameter
        if left_tape:  # Der Sensor steht jetzt an der hinteren Bandkante.
            self._drive.straight((pitch_mm - TAPE_WIDTH_MM) // 2 + SENSOR_OFFSET_MM)

    def _drive_until(self, on_tape, limit_mm):
        """Wartet beim Fahren, bis der Sensor Band sieht bzw. verlässt. False, wenn nach `limit_mm` nichts kam."""
        start = self._drive.distance()
        while self._sees_tape() != on_tape:
            if abs(self._drive.distance() - start) > limit_mm:
                return False
            wait(_POLL_MS)
        return True

    def _sees_tape(self):
        return self._sensor.reflection() < TAPE_REFLECTION_MAX

    # --- Gesten und Sounds ------------------------------------------------

    def perform(self, gesture, sound):
        """Spielt Geste und Sound gleichzeitig ab (der Sound läuft zum ersten Schritt)."""
        steps = GESTURES[gesture]
        tones = SOUNDS[sound]
        try:
            if steps:
                self._start_step(steps[0])
                self._play_tones(tones)
                wait(max(0, _step_duration_ms(steps[0]) - _tones_duration_ms(tones)))
                for step in steps[1:]:
                    self._start_step(step)
                    wait(_step_duration_ms(step))
            else:
                self._play_tones(tones)
        except Exception as error:
            # Ein Problem bei der Geste (Motor, Lautsprecher) soll den Kampf nicht beenden:
            # Die Meldung steht in der Programmausgabe, und das Spiel läuft weiter.
            print("Geste/Sound fehlgeschlagen:", type(error).__name__, error)
        self._release_motors()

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
                try:
                    motor.stop()
                except Exception as error:
                    print("Motor stoppen fehlgeschlagen:", type(error).__name__, error)


def _connect(device_class, port):
    try:
        return device_class(port)
    except OSError:  # an diesem Port hängt kein passendes Gerät
        return None


def _step_duration_ms(step):
    left_degrees, right_degrees, speed = step
    return max(abs(left_degrees), abs(right_degrees)) * 1000 // speed + _SETTLE_MS


def _tones_duration_ms(tones):
    return sum(duration for _, duration in tones)
