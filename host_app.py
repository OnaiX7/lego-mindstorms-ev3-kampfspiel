"""Programmablauf des Spielleiters: Modus wählen, Mitspieler finden, Spiel laufen lassen."""

from battle import Battle
from config import GAME_MODES
from game import Game
from mqtt_link import HostLink
from protocol import PlayerTimeout
from remote_body import RemoteBody
from roster import create_fighters


def run_host(local_body, screen, menu):
    fighters = create_fighters(_choose_team_size(menu))
    screen.show_message(["Verbinde mit", "MQTT-Broker..."])
    link = HostLink()
    link.connect()
    try:
        bodies = [local_body] + _wait_for_players(link, screen, len(fighters))
        Game(fighters, bodies, Battle(fighters)).play()
        menu.wait_for_confirm()
    finally:
        link.broadcast_end()
        link.disconnect()


def _choose_team_size(menu):
    labels = [label for label, _ in GAME_MODES]
    return GAME_MODES[menu.choose("Spielmodus", labels)][1]


def _wait_for_players(link, screen, fighter_count):
    """Wartet nacheinander, bis sich jeder Mitspieler-Slot per Ping meldet."""
    bodies = []
    for slot in range(1, fighter_count):
        body = RemoteBody(link, slot)
        _wait_until_ready(body, screen, slot)
        bodies.append(body)
    return bodies


def _wait_until_ready(body, screen, slot):
    while True:
        screen.show_message(["Warte auf", "Spieler {}...".format(slot + 1)])
        try:
            body.ping()
            return
        except PlayerTimeout:
            pass  # Mitspieler ist noch nicht da: weiter warten
