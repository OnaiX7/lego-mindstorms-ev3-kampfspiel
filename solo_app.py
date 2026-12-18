"""Programmablauf für ein Spiel mit nur einem EV3: der Spieler gegen den Computer.

Der Computergegner ist nur auf dem Display zu sehen (er hat keinen Roboter).
"""

from pybricks.tools import wait

from battle import Battle
from computer_player import ComputerBody
from game import Game
from roster import create_fighters


def run_solo(local_body, screen, menu):
    battle = Battle(create_fighters())
    computer = ComputerBody(battle.fighters[1], battle, wait)
    Game(battle, [local_body, computer], wait).play()
    menu.wait_for_confirm()
