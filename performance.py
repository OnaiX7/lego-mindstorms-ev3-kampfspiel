"""Vokabular für das, was ein Roboter bei einer Aktion zeigt.

Die Spiellogik kennt nur diese Namen. Wie ein Roboter eine Geste oder einen
Sound umsetzt, entscheidet allein `ev3_robot.py`.
"""


class Gesture:
    NONE = "none"
    LUNGE = "lunge"  # Vorstoßen und zurück
    SPIN = "spin"    # Drehung auf der Stelle
    SHAKE = "shake"  # Wackeln
    BOW = "bow"      # Verbeugen / Nicken


class Sound:
    NONE = "none"
    CRASH = "crash"
    WHIRR = "whirr"
    SIREN = "siren"
    LASER = "laser"
    REPAIR = "repair"
    VICTORY = "victory"
    DEFEAT = "defeat"
