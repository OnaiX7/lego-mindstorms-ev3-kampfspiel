"""Programmablauf des Spielleiters: Modus wählen, Mitspieler verbinden, Spiel laufen lassen."""

from battle import Battle
from bluetooth_link import HostLink
from config import GAME_MODES
from game import Game
from remote_body import RemoteBody
from roster import create_fighters


def run_host(local_body, screen, menu):
    fighters = create_fighters(_choose_team_size(menu))
    link = HostLink(client_count=len(fighters) - 1)
    bodies = [local_body] + _connect_players(link, screen, len(fighters))
    try:
        Game(fighters, bodies, Battle(fighters)).play()
        menu.wait_for_confirm()
    finally:
        link.broadcast_end()


def _choose_team_size(menu):
    labels = [label for label, _ in GAME_MODES]
    return GAME_MODES[menu.choose("Spielmodus", labels)][1]


def _connect_players(link, screen, fighter_count):
    """Wartet auf alle Mitspieler-EV3 und prüft, ob jeder Slot besetzt ist."""
    screen.show_message(["Warte auf", "{} Mitspieler...".format(fighter_count - 1)])
    link.wait_for_clients()
    bodies = [RemoteBody(link, slot) for slot in range(1, fighter_count)]
    for body in bodies:
        body.ping()
    return bodies
