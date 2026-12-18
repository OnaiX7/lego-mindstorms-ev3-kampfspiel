"""Programmablauf des Spielleiters: Mitspieler finden und das Spiel laufen lassen."""

from pybricks.tools import wait

from battle import Battle
from game import Game
from config import PLAYER_SLOT
from mqtt_link import HostLink
from protocol import PlayerTimeout
from remote_body import RemoteBody
from roster import create_fighters


def run_host(local_body, screen, menu):
    screen.show_message(["Verbinde mit", "MQTT-Broker..."])
    link = HostLink(PLAYER_SLOT)
    link.connect()
    try:
        remote_body = _wait_for_player(link, screen)
        Game(Battle(create_fighters()), [local_body, remote_body], wait).play()
        menu.wait_for_confirm()
    finally:
        link.send_end()
        link.disconnect()


def _wait_for_player(link, screen):
    """Wartet, bis sich der Mitspieler-EV3 per Ping meldet."""
    body = RemoteBody(link)
    while True:
        screen.show_message(["Warte auf", "Mitspieler..."])
        try:
            body.ping()
            return body
        except PlayerTimeout:
            pass  # Mitspieler ist noch nicht da: weiter warten
