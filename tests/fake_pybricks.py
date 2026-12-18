"""Ersatz für die Teile von `pybricks`, die der EV3-Code braucht (nur für Tests am PC).

Das Fahrwerk wird eindimensional simuliert: Der Roboter fährt entlang einer Linie,
auf der alle `PITCH` mm ein Klebeband liegt. Der Farbsensor sitzt `SENSOR_OFFSET`
mm vor der Radachse (ev3_robot.SENSOR_OFFSET_MM) und sieht das Band, wenn er darüber steht.
"""

import sys
import types

# Die Simulation liest diese Werte; Tests dürfen sie ändern.
state = {
    "x": 0.0,            # Position der Radachse in mm (0 = Mitte des Startfeldes)
    "speed": 0.0,        # aktuelle Fahrgeschwindigkeit in mm/s
    "pitch": 350,        # Abstand der Feldmitten in mm
    "tape": 50,          # Breite des Bandes in mm
    "sensor_offset": 80,
    "log": [],           # alle Fahrbefehle
    "missing": set(),    # Ports, an denen kein Gerät hängt
}


def reset():
    state.update(x=0.0, speed=0.0, pitch=350, tape=50, sensor_offset=80, log=[], missing=set())


class Port:
    B, C, S3 = "B", "C", "S3"


class Stop:
    HOLD, BRAKE, COAST = "hold", "brake", "coast"


class Button:
    UP, DOWN, LEFT, RIGHT, CENTER = "up", "down", "left", "right", "center"


class Color:
    BLACK = "black"


def wait(milliseconds):
    state["x"] += state["speed"] * milliseconds / 1000.0


class StopWatch:
    def time(self):
        return 0


class _Device:
    def __init__(self, port):
        if port in state["missing"]:
            raise OSError("kein Geraet an diesem Port")
        self.port = port


class Motor(_Device):
    def run_angle(self, speed, rotation_angle, then=Stop.HOLD, wait=True):  # wie die Pybricks-2-Doku
        state["log"].append(("run_angle", self.port, speed, rotation_angle))

    def stop(self):
        state["log"].append(("motor_stop", self.port))


class ColorSensor(_Device):
    def reflection(self):
        sensor = state["x"] + state["sensor_offset"]
        inner = state["pitch"] - state["tape"]
        phase = sensor % state["pitch"]
        return 5 if inner / 2 <= phase <= inner / 2 + state["tape"] else 60


class DriveBase:
    def __init__(self, left, right, wheel_diameter, axle_track):
        self.start = state["x"]

    def drive(self, speed, turn_rate):
        state["speed"] = speed
        state["log"].append(("drive", speed))

    def stop(self):  # wie in Pybricks: ohne Parameter
        state["speed"] = 0.0
        state["log"].append(("stop",))

    def straight(self, distance):
        state["x"] += distance
        state["log"].append(("straight", distance))

    def turn(self, angle):
        state["log"].append(("turn", angle))

    def distance(self):
        return state["x"]


class FakeSpeaker:
    def __init__(self):
        self.beeps = []

    def beep(self, frequency, duration):
        self.beeps.append((frequency, duration))


class FakeScreen:
    """Zeichenfläche, die prüft, dass nichts außerhalb des Displays landet."""

    WIDTH, HEIGHT = 178, 128

    def __init__(self):
        self.calls = []

    def clear(self):
        self.calls = []

    def _check(self, *points):
        for x, y in zip(points[::2], points[1::2]):
            assert 0 <= x < self.WIDTH and 0 <= y < self.HEIGHT, "ausserhalb: {}".format((x, y))

    def draw_text(self, x, y, text, **kwargs):
        # Schrift: ca. 8 Pixel Breite und 16 Pixel Höhe pro Zeichen/Zeile
        self._check(x, y, x + 8 * len(text) - 1, y + 15)
        self.calls.append(("text", x, y, text))

    def draw_line(self, x1, y1, x2, y2, width=1, color=None):
        self._check(x1, y1, x2, y2)
        self.calls.append(("line", x1, y1, x2, y2, width))

    def draw_box(self, x1, y1, x2, y2, r=0, fill=False, color=None):
        self._check(x1, y1, x2, y2)
        self.calls.append(("box", x1, y1, x2, y2, fill))

    def draw_circle(self, x, y, r, fill=False, color=None):
        self._check(x - r, y - r, x + r, y + r)
        self.calls.append(("circle", x, y, r, fill))

    def texts(self):
        return [call[3] for call in self.calls if call[0] == "text"]


class FakeEv3:
    def __init__(self):
        self.screen = FakeScreen()
        self.speaker = FakeSpeaker()
        self.buttons = None


_MODULES = ("pybricks", "pybricks.ev3devices", "pybricks.parameters", "pybricks.robotics", "pybricks.tools")
_DEPENDENT = ("ev3_robot", "ev3_menu", "ev3_screen")


def install():
    reset()
    parameters = types.ModuleType("pybricks.parameters")
    parameters.Port, parameters.Stop, parameters.Button, parameters.Color = Port, Stop, Button, Color
    ev3devices = types.ModuleType("pybricks.ev3devices")
    ev3devices.Motor, ev3devices.ColorSensor = Motor, ColorSensor
    robotics = types.ModuleType("pybricks.robotics")
    robotics.DriveBase = DriveBase
    tools = types.ModuleType("pybricks.tools")
    tools.wait, tools.StopWatch = wait, StopWatch
    package = types.ModuleType("pybricks")
    sys.modules.update({
        "pybricks": package,
        "pybricks.parameters": parameters,
        "pybricks.ev3devices": ev3devices,
        "pybricks.robotics": robotics,
        "pybricks.tools": tools,
    })


def uninstall():
    for name in _MODULES + _DEPENDENT:
        sys.modules.pop(name, None)
