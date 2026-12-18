"""Ersatz für `umqtt.simple` und `pybricks.tools` mit einem Broker im Arbeitsspeicher.

Damit läuft `mqtt_link.py` am PC, ohne Broker und ohne EV3. `install()` trägt
die Fake-Module in `sys.modules` ein, `uninstall()` entfernt sie wieder.
"""

import sys
import threading
import time
import types

_BROKER_LOCK = threading.Lock()
_SUBSCRIBERS = {}  # topic -> Liste der FakeMqttClient


class FakeMqttException(Exception):
    pass


class FakeMqttClient:
    def __init__(self, client_id, server, port=0, user=None, password=None, keepalive=0):
        self.client_id = client_id
        self.connected = False
        self._callback = None
        self._queue = []

    def set_callback(self, callback):
        self._callback = callback

    def connect(self):
        self.connected = True

    def disconnect(self):
        self.connected = False

    def subscribe(self, topic, qos=0):
        with _BROKER_LOCK:
            _SUBSCRIBERS.setdefault(topic, []).append(self)

    def publish(self, topic, msg, retain=False, qos=0):
        if isinstance(msg, str):
            msg = msg.encode()
        with _BROKER_LOCK:
            for subscriber in _SUBSCRIBERS.get(topic, []):
                subscriber._queue.append((topic.encode(), msg))

    def check_msg(self):
        with _BROKER_LOCK:
            message = self._queue.pop(0) if self._queue else None
        if message is not None:
            self._callback(*message)


class FakeStopWatch:
    def __init__(self):
        self._start = time.monotonic()

    def time(self):
        return int((time.monotonic() - self._start) * 1000)


def fake_wait(milliseconds):
    time.sleep(0.0005)  # Tests sollen schnell laufen


def install():
    _SUBSCRIBERS.clear()
    simple = types.ModuleType("umqtt.simple")
    simple.MQTTClient = FakeMqttClient
    simple.MQTTException = FakeMqttException
    umqtt = types.ModuleType("umqtt")
    umqtt.simple = simple
    tools = types.ModuleType("pybricks.tools")
    tools.StopWatch = FakeStopWatch
    tools.wait = fake_wait
    pybricks = types.ModuleType("pybricks")
    pybricks.tools = tools
    sys.modules.update({
        "umqtt": umqtt,
        "umqtt.simple": simple,
        "pybricks": pybricks,
        "pybricks.tools": tools,
    })


def uninstall():
    for name in ("umqtt", "umqtt.simple", "pybricks", "pybricks.tools", "mqtt_link"):
        sys.modules.pop(name, None)
