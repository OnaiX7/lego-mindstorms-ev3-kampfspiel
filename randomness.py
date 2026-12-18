"""Dünne Hülle um den Zufallsgenerator.

MicroPython bringt `urandom` mit, normales Python `random`. Der Rest des
Programms muss das nicht wissen und nutzt nur `randint`. Zusätzlich lässt
sich das Modul in Tests durch ein Stub-Objekt mit gleicher Schnittstelle
ersetzen.
"""

import time

try:
    import urandom as _backend
except ImportError:
    import random as _backend

try:
    _backend.seed(int(time.time() * 1000) % 1000000)
except Exception:  # Seeding ist nur eine Zugabe, kein Muss
    pass


def randint(low, high):
    """Zufällige ganze Zahl von `low` bis einschließlich `high`."""
    return _backend.randint(low, high)
