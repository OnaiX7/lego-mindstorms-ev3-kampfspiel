"""Schnittstelle zwischen Spiellogik und dem "Körper" eines Kämpfers.

Ein Körper kann ein EV3 am selben Gerät (LocalBody), ein EV3 per MQTT
(RemoteBody), der Computergegner (ComputerBody) oder eine Konsole am PC
(tools/console_body.py) sein. Die Spiellogik kennt nur diese Schnittstelle.

Felder sind Tupel (Spalte, Zeile). Fahrbefehle ("legs") sind Listen aus
[Drehwinkel in Grad, Abstand zur nächsten Feldmitte in mm].
"""


class FighterBody:
    def show_status(self, view):
        """Zeigt das Spielfeld, HP und die aktuelle Aktion an (`view` ist ein StatusView)."""
        raise NotImplementedError

    def choose_destination(self, own, enemy, allowed):
        """Lässt den Spieler ein Zielfeld für diesen Zug wählen.

        `allowed` enthält alle erreichbaren Felder inklusive `own` (= stehen bleiben).
        """
        raise NotImplementedError

    def choose_move(self, move_names):
        """Lässt den Spieler eine Fähigkeit wählen. Liefert den Index (der letzte Eintrag ist "Warten")."""
        raise NotImplementedError

    def walk(self, legs):
        """Fährt die Felder des Weges ab (blockiert bis zum Ende)."""
        raise NotImplementedError

    def turn(self, degrees):
        """Dreht den Roboter auf der Stelle (+ = rechts, - = links)."""
        raise NotImplementedError

    def perform(self, move_id):
        """Führt Bewegung und Sound der Fähigkeit aus (blockiert bis zum Ende)."""
        raise NotImplementedError

    def show_result(self, has_won):
        """Zeigt Sieg bzw. Niederlage."""
        raise NotImplementedError
