"""Schnittstelle zwischen Spiellogik und dem "Körper" eines Kämpfers.

Ein Körper kann ein EV3 am selben Gerät (LocalBody), ein EV3 per Bluetooth
(RemoteBody) oder eine Konsole am PC (tools/console_body.py) sein. Die
Spiellogik kennt nur diese Schnittstelle.
"""


class FighterBody:
    def show_status(self, name, hp, max_hp, action_text):
        """Zeigt Name, HP und die aktuelle Aktion an."""
        raise NotImplementedError

    def choose_move(self, move_names):
        """Lässt den Spieler eine Attacke wählen. Liefert den Index."""
        raise NotImplementedError

    def choose_target(self, target_names):
        """Lässt den Spieler ein Ziel wählen. Liefert den Index."""
        raise NotImplementedError

    def perform(self, move_id):
        """Führt Bewegung und Sound der Attacke aus (blockiert bis zum Ende)."""
        raise NotImplementedError

    def show_result(self, has_won):
        """Zeigt Sieg bzw. Niederlage."""
        raise NotImplementedError
