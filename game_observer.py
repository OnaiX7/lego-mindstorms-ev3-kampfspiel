"""Beobachter des Spielablaufs, z. B. die Webseite. Alle Methoden tun standardmäßig nichts.

Das Spiel meldet hier nur, was passiert; es weiß nicht, wer zuhört.
"""


class GameObserver:
    def game_started(self):
        pass

    def turn_started(self, fighter):
        """`fighter` ist jetzt dran."""

    def fighter_moved(self, fighter, destination):
        """`fighter` läuft zum Feld `destination` (Position und Blickrichtung sind schon aktuell)."""

    def move_used(self, fighter, move):
        """`fighter` setzt `move` ein; der Schaden ist noch nicht berechnet."""

    def move_resolved(self, result):
        """Die Wirkung steht fest (`result` ist ein ActionResult)."""

    def turn_ended(self, fighter, move):
        """Der Zug ist verbucht. `move` ist None, wenn der Kämpfer nur gewartet hat."""

    def game_finished(self, winner):
        pass
