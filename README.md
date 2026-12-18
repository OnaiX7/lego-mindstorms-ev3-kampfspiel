# EV3 Battle – rundenbasierter Roboterkampf

Ein Pokémon-artiges Kampfspiel für LEGO Mindstorms EV3 (MicroPython / Pybricks).
Die Roboter kämpfen nicht wirklich: Sie führen **Bewegungen und Sounds** aus.
Treffer, Schaden und HP werden im Programm berechnet und auf dem **Display** jedes
Roboters angezeigt (HP-Balken, HP-Zahlen, aktuelle Aktion).

- **1 gegen 1** → 2 EV3
- **2 gegen 2** → 4 EV3 (Team A: Slot 0 + 1, Team B: Slot 2 + 3)
- Jeder Spieler wählt seine Attacke mit den Tasten **seines eigenen** EV3.

> **Stand:** Die Spiellogik und das Bluetooth-Protokoll sind am PC getestet
> (27 Unit-Tests + Simulation). Der EV3-Teil (Display, Motoren, Bluetooth) ist
> **noch nicht auf echter Hardware ausprobiert**, weil hier kein EV3 zur Verfügung stand.
> Siehe „Bekannte Annahmen" unten.

## Starten

1. **Gesamten Ordner** (ohne `tests/` und `tools/`) als Projekt auf **jeden** EV3 laden.
   Auf allen Geräten läuft dasselbe `main.py`.
2. Bluetooth auf allen EV3 koppeln (Spielleiter ↔ jeder Mitspieler).
3. `config.py`: `HOST_NAME` auf den Bluetooth-Namen **oder die MAC-Adresse** des
   Spielleiter-EV3 setzen. Der Standard `ev3dev` ist bei mehreren Geräten oft
   nicht eindeutig – dann die MAC-Adresse nehmen.
4. Programm auf allen EV3 starten und im Menü die Rolle wählen:
   - ein EV3 → **Spielleiter**, danach Modus (1 gegen 1 / 2 gegen 2)
   - die anderen → **Mitspieler** und ihren Platz (Spieler 2, 3, 4)
5. Der Spielleiter wartet, bis alle verbunden sind, und prüft jeden Platz per Ping.

**Bedienung:** Hoch/Runter = Auswahl, Mittlere Taste = bestätigen.

**Roboter-Aufbau:** Standard sind zwei Motoren an **Port B (links)** und **Port C (rechts)**.
Ohne Motoren läuft das Spiel trotzdem – es gibt dann nur Sounds.

## Am PC testen (ohne EV3)

```bash
python -m unittest discover -s tests -t .      # Unit-Tests
python -m tools.simulate                       # 1 gegen 1, alle spielen zufällig
python -m tools.simulate --team-size 2         # 2 gegen 2
python -m tools.simulate --human               # Slot 0 selbst per Tastatur steuern
```

Die Simulation schickt die Befehle der Slots 1–3 durch das echte Textprotokoll
(`RemoteBody` → `BodyServer`), nur der Bluetooth-Transport wird ersetzt.

## Architektur

Schichten – jede kennt nur die darunterliegende, Hardware steckt ganz außen:

```
main.py ── Rolle wählen
 ├─ host_app.py     Spielleiter: Modus wählen, Spieler verbinden, Game starten
 └─ client_app.py   Mitspieler: verbinden, BodyServer bedienen

game.py             Spielablauf (Runden, Fragen, Anzeigen)      ← reine Logik
battle.py           Regeln (Treffer, Schaden, Reihenfolge, Sieg) ← reine Logik
fighter.py roster.py moves.py messages.py config.py            ← reine Daten/Texte

fighter_body.py     Schnittstelle "Körper eines Kämpfers"
 ├─ local_body.py   dieser EV3  → ev3_screen.py, ev3_menu.py, ev3_robot.py
 └─ remote_body.py  anderer EV3 → protocol.py → bluetooth_link.py
                                        └─ (Gegenseite) body_server.py → LocalBody
```

Der Kern (`game.py`, `battle.py`) weiß nicht, ob ein Kämpfer ein lokaler EV3,
ein EV3 per Bluetooth oder eine Konsole am PC ist – er spricht nur mit `FighterBody`.

**Ablauf einer Runde**
1. Jeder lebende Kämpfer wählt am eigenen EV3 Attacke (und bei 2 Gegnern das Ziel).
2. Sortierung nach `speed` (Gleichstand: Zufall).
3. Pro Aktion: Ansage auf allen Displays → Roboter führt Bewegung + Sound aus →
   Regeln berechnen das Ergebnis → neuer HP-Stand auf allen Displays.
4. Ist ein Ziel schon besiegt, trifft die Attacke den nächsten lebenden Gegner.
5. Sobald nur noch ein Team lebt: „GEWONNEN!" / „VERLOREN..." mit Sound und Geste.

## Erweitern

| Ziel | Wo |
|---|---|
| Neue Attacke | `moves.py`: Eintrag in `_CATALOG`; Name zu einem Kämpfer in `roster.py` hinzufügen |
| Neuer Kämpfer / Werte ändern | `roster.py` (`_TEMPLATES`) |
| Neue Geste oder neuer Sound | Name in `performance.py`, Umsetzung in `ev3_robot.py` (`GESTURES`, `SOUNDS`) |
| Anderer Roboterbau (Arme, Greifer…) | nur `ev3_robot.py` anpassen |
| Neue Regel (Status, Block, Typen) | `battle.py`, Texte in `messages.py` |
| Computergegner | neue Klasse von `FighterBody` ableiten, die `choose_move` automatisch beantwortet |

Hinweis: Anzeigetexte bitte ohne Umlaute halten (Schriftart des EV3). Texte dürfen kein `;` enthalten
(wird automatisch durch `,` ersetzt).

## Bekannte Annahmen (auf echter Hardware prüfen)

- **Pybricks-API**: Das Projekt nutzt die API von Pybricks 2.x für EV3
  (`EV3Brick`, `Motor.run_angle(..., wait=False)`, `screen.draw_box/draw_text`,
  `pybricks.messaging`). Der Code vermeidet f-Strings, `enum`, `dataclasses` und
  `typing`, damit er auch auf älteren MicroPython-Ständen läuft.
- **`speaker.beep()`** wird als blockierend für die Tondauer angenommen.
  Falls nicht, nach jedem `beep` in `Ev3Robot._play_tones` ein `wait(duration)` einfügen.
- **Bluetooth**: Beim Spielleiter wird `wait_for_connection(count)` mit der Anzahl der
  Mitspieler aufgerufen. Läuft ein Mitspieler nicht mehr, bricht das Spiel nach den
  Timeouts aus `config.py` mit einer Fehlermeldung ab.
- **Gesten**: Gradzahlen/Tempo in `GESTURES` sind Startwerte und hängen vom Roboterbau ab.
