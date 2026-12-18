# EV3 Battle – Taktikkampf auf dem Spielfeld (1 gegen 1)

Ein rundenbasiertes Kampfspiel für LEGO Mindstorms EV3 (MicroPython), angelehnt an die Kämpfe
in *South Park: Der Stab der Wahrheit / Die rektakuläre Zerreißprobe*: Es gibt ein **Spielfeld**,
auf dem sich die Roboter bewegen, **Reichweiten** für jede Fähigkeit, **Rückstoß** gegen die Wand
und eine **Zeitleiste**, die bestimmt, wer dran ist.

Die Roboter fahren **wirklich über das Feld**. Treffer, Schaden und HP werden im Programm berechnet
und auf dem Display jedes EV3 angezeigt (Spielfeld, HP-Balken, aktuelle Aktion).

Drei Wege zu spielen:

- **Webseite** (empfohlen) – am PC im Browser: 15 Pokémon zur Auswahl, Spielfeld mit Zugvorschau,
  Zeitleiste und Effekten. Die Roboter hängen per **WLAN und MQTT** daran und fahren und kämpfen
  mit, oder es wird nur am Bildschirm gespielt. Siehe „Die Webseite".
- **Gegen Computer am EV3** – ein EV3 genügt. Du bist „Rex“, der Computer spielt „Volt“ und ist nur
  auf dem Display zu sehen. Kein WLAN, kein Broker.
- **2 EV3 ohne Webseite** – ein EV3 ist der **Spielleiter** („Rex“, berechnet das Spiel), der andere der
  **Mitspieler** („Volt“). Beide sprechen per MQTT miteinander.

> **Stand:** Spielregeln, Webseite, Nachrichtenprotokoll, MQTT-Schicht, Display-Layout und Fahrlogik sind
> am PC getestet (174 Tests; EV3-Teile gegen eine simulierte `pybricks`-Bibliothek). Die Webseite lief
> außerdem im Browser durch (Auswahl, ganze Kämpfe, Handy-Ansicht) und mit echtem MQTT-Broker (Mosquitto)
> und simulierten Robotern. **Auf echter EV3-Hardware ist noch nichts ausprobiert**, die Fahr- und
> Sensorwerte müssen kalibriert werden. Siehe „Kalibrieren" und „Bekannte Annahmen".

## Das Spielfeld

Aus Sicht von oben, 4 Spalten × 6 Zeilen, Felder mit schwarzem Klebeband (5 cm) abgegrenzt.
Alle Linien sind gleich (schwarzes Band), es gibt keine besondere Mittellinie. `X` = Startfelder:

```
        Spalte 1   2   3   4
              ┌───┬───┬───┬───┐
   Zeile 1    │   │   │   │   │
              ├───┼───┼───┼───┤
   Zeile 2    │   │ X │   │   │   ← Spielleiter "Rex", schaut nach unten (Süden)
              ├───┼───┼───┼───┤
   Zeile 3    │   │   │   │   │
              ├───┼───┼───┼───┤
   Zeile 4    │   │   │   │   │
              ├───┼───┼───┼───┤
   Zeile 5    │   │ X │   │   │   ← Mitspieler "Volt", schaut nach oben (Norden)
              ├───┼───┼───┼───┤
   Zeile 6    │   │   │   │   │
              └───┴───┴───┴───┘
```

Die Roboter werden **in die Feldmitte** gestellt und **schauen zum Gegner**.
Im Code sind Felder Tupel `(Spalte, Zeile)` ab 0 (Rex startet auf `(1, 1)`, Volt auf `(1, 4)`).

**Maße** (`config.py`): Felder 35 cm × 30 cm (freie Fläche zwischen den Bändern), Band 5 cm.
Welche der beiden Maße waagerecht und welche senkrecht gilt, war nicht eindeutig: Angenommen sind
`FIELD_WIDTH_CM = 35` (von links nach rechts) und `FIELD_DEPTH_CM = 30` (von oben nach unten).
Stimmt das nicht, einfach in `config.py` tauschen. Auch wenn die Maße das Feld samt Band meinen,
fährt der Roboter dank Sensor trotzdem genau in die Feldmitte (siehe „Fahren").

## Die Regeln

**Zug:** Ein Zug besteht aus **Laufen** und danach einer **Fähigkeit** oder **Warten**.

1. **Laufen:** Der Spieler wählt auf dem Display mit den Pfeiltasten ein Feld (Punkte zeigen,
   wohin er darf; Mitte bestätigt; das eigene Feld = stehen bleiben). Rex darf bis zu 3 Felder laufen,
   Volt 2 – nur waagerecht/senkrecht, nicht über das Feld des Gegners und nicht vom Spielfeld.
2. **Fähigkeit:** Angeboten werden nur Fähigkeiten, die den Gegner **von diesem Feld aus erreichen**.
   Dazu kommt immer „Warten“ (beendet den Zug schnell).
3. Bei einem Angriff **dreht sich der Roboter zum Gegner**, führt Bewegung und Sound aus,
   und der Schaden wird berechnet (Stärke ± 3).

**Reichweiten** (`moves.py`):

| Fähigkeit | Wirkung | Muster | Stärke | Dauer | Rückstoß |
|---|---|---|---|---|---|
| Rammen | Schaden | Nahkampf: nur die 4 Nachbarfelder | 20 | 10 | 1 Feld |
| Wirbel | Schaden | Fläche: Umkreis 1 (auch diagonal) | 24 | 14 | – |
| Sirene | Schaden | Fläche: Umkreis 2 | 10 | 8 | – |
| Laser | Schaden | Linie: gleiche Zeile/Spalte, bis 3 Felder | 18 | 11 | – |
| Reparatur | heilt sich selbst | nur selbst | 25 | 12 | – |

**Rückstoß:** Ein Treffer mit Rückstoß schleudert den Gegner vom Angreifer weg. Der Roboter des
Opfers **fährt wirklich** auf das neue Feld. Würde er über den Spielfeldrand fliegen, bleibt er stehen
und bekommt **8 Zusatzschaden pro blockiertem Feld** („Wand“).

**Zeitleiste (wer ist dran?):** Es gibt keine festen Runden. Jeder Kämpfer hat eine Zeit; wer die
kleinste hat, ist dran. Nach dem Zug wächst die Zeit um `Dauer × 100 / Tempo`. Schwere Fähigkeiten
(Wirbel) und langsame Kämpfer (Rex, Tempo 10 gegen Volts 12) kommen also später wieder dran,
schnelle Fähigkeiten und „Warten“ früher. Ein schneller Kämpfer kann auch zweimal hintereinander ziehen.

**Sieg:** Wer den Gegner auf 0 HP bringt, gewinnt.

## Die Webseite

Die Webseite ist die Steuerung des Spiels. Der Server (`web/`, Python mit Flask) führt unsere Regeln
aus (`battle.py`, `game.py`); der Browser zeigt den Stand und schickt die Klicks der Spieler. Die
Roboter bekommen ihre Befehle per MQTT, genau wie beim Spielleiter-EV3.

**Starten** (am PC, Python 3.10 oder neuer):

```bash
pip install -r requirements.txt
python -m web.server
```

Beim Start zeigt das Programm zwei Adressen: `http://127.0.0.1:5000` für diesen PC und
`http://<IP-des-PCs>:5000` für Handys und andere PCs im selben WLAN/Netzwerk (z. B. damit jeder Spieler an
seinem Gerät steuert). Falls die Windows-Firewall fragt, den Zugriff für „Privates Netzwerk" erlauben.
`--port` ändert den Port, `--broker 192.168.x.x` die Adresse des MQTT-Brokers (Standard aus `config.py`).
Die Seite hat keinen Login: Wer sie öffnet, steuert die Roboter, also nur in einem vertrauten Netz
verwenden. Nur für diesen PC: `--host 127.0.0.1`.

**„Roboter prüfen" zeigt rot?** `python -m tools.mqtt_monitor` zeigt, was über den Broker läuft: Siehst du die
`ping`-Befehle der Webseite (Nachrichten mit `"command"`), aber keine Antwort (Nachrichten mit `"value"`),
läuft der EV3 nicht im richtigen Menüpunkt oder hat andere Einstellungen (Topic, Slot). Siehst du nichts, stimmen Broker,
Login oder Zugriffsrechte nicht.

Genauer testen ohne Spiel: Am EV3 im Menü **„MQTT-Test“** wählen (zeigt zuerst, ob `mqtt_secrets.py` gefunden
wurde, dann gesendete und empfangene Nachrichten; die Mitteltaste beendet) und am PC
`python -m tools.mqtt_monitor --test` starten. Der PC sollte die Nachrichten des EV3 sehen und der EV3 die
des PCs. Fehlt eine Richtung, liegt es an Login, Zugriffsrechten oder am Topic, nicht am Spiel.

**Ablauf:**

1. **Auswahl:** Für „Spieler oben“ und „Spieler unten“ je ein Pokémon wählen und einstellen, ob ein Mensch
   oder der Computer spielt. Die Aufstellung zeigt beide auf ihren Startkreuzen.
2. **Wo wird gekämpft?** *Nur am Bildschirm* braucht nichts weiter. *Mit Robotern* fragt vorher beide EV3
   per MQTT an („Roboter prüfen“) und startet nur, wenn beide antworten.
3. **Zug:** Erst ein Zielfeld anklicken (die Zahl auf einem Feld zeigt, wie viele Fähigkeiten man von dort
   einsetzen kann), dann eine Fähigkeit. Fährt man mit der Maus über eine Fähigkeit, zeigt das Feld
   als Warnband, welche Felder sie trifft, und die Zeitleiste, wann man danach wieder dran ist.
   Auf Touchscreens tippt man zur Vorschau einmal und zum Bestätigen ein zweites Mal.
4. **Effekte:** Laser, Wirbel und Sirene sehen unterschiedlich aus; Schaden, Heilung und der Aufprall an
   der Wand erscheinen als Zahlen über der Figur. Der Verlauf rechts unten protokolliert alles.

„Dieses Gerät steuert“ (unter dem Verlauf) legt fest, welchen Spieler ein Browser bedienen darf, so
können zwei Geräte gegeneinander spielen.

**Roboter anschließen:**

1. Broker, WLAN und `mqtt_secrets.py` wie unter „Voraussetzungen“ einrichten. Der PC muss den Broker
   erreichen (läuft er auf demselben PC, geht `--broker 127.0.0.1`).
2. Auf dem **oberen** Roboter im EV3-Menü **„Web: Roboter oben“** starten, auf dem **unteren**
   **„Mitspieler unten“**. Beide warten dann auf Befehle.
3. Auf der Webseite „Mit Robotern“ wählen. Die Roboter fahren, drehen, spielen Geste und Sound ihrer
   Fähigkeit und zeigen Feld, HP und Aktion auf ihrem Display; die Webseite wartet auf jeden Befehl.
   Sieht der Browser „Roboter fährt …“, ist der Roboter noch unterwegs.

Welches Pokémon wo steht, ist für die Roboter egal: Sie bekommen nur Fahr- und Aktionsbefehle.
Die Werte der Pokémon stehen in `roster.py` und sind per Simulation ausbalanciert (jedes gewinnt
etwa 40–55 % seiner Kämpfe gegen den Computergegner). Die **Typen** der Pokémon werden nur angezeigt;
es gelten ausschließlich die Regeln dieses Projekts (keine Typ-Vorteile, keine Trefferchance).

**Aussehen und Rechte:** Die Webseite nutzt keine Bilder aus diesem Repository. Die Pokémon-Artworks
lädt der Browser beim Anzeigen von PokeAPI (<https://github.com/PokeAPI/sprites>); ohne Internet erscheint der
Anfangsbuchstabe statt des Bildes. Pokémon und ihre Figuren gehören den Rechteinhabern, das Projekt ist
ein Fan-Projekt für den Unterricht. Die Schrift Bricolage Grotesque (SIL Open Font License, Lizenztext in
`web/static/fonts/`) liegt lokal im Projekt. Charakterliste und Grundidee der Seite stammen aus dem
Projekt `pokemon_ev3_battle`.

## Voraussetzungen und Einrichten

**Roboter:** Zwei Motoren (Standard: Port B links, Port C rechts) und ein **Farbsensor vorne**
(Standard: Port S3), der nach unten auf den Boden schaut. Ohne Motoren gibt es nur Sounds, ohne Sensor
fährt der Roboter „blind“ die Solldistanz.

**Gegen Computer:** Projekt auf den EV3 laden, starten, „Gegen Computer“ wählen. Fertig.

**Webseite oder 2 EV3** zusätzlich:

1. **MQTT-Broker** im selben Netz, z. B. Mosquitto auf einem PC oder Raspberry Pi.
2. **WLAN auf beiden EV3** (WLAN-Stick), einrichtbar im EV3-Menü „Wireless and Networks“. Das Programm
   verbindet sich nicht selbst mit dem WLAN, nur mit dem Broker.
3. **`umqtt.simple`** muss auf dem EV3 für MicroPython verfügbar sein.
4. In `config.py` die Broker-Adresse eintragen: `MQTT_BROKER_IP`, bei Bedarf `MQTT_BROKER_PORT`
   und `MQTT_TOPIC`.
5. Zugangsdaten: `mqtt_secrets.example.py` nach **`mqtt_secrets.py`** kopieren und Benutzer/Passwort
   eintragen (ohne Login beide auf `None`). Diese Datei steht in `.gitignore` und landet
   **nie im Repository**.
6. Den **gesamten Ordner** (ohne `tests/`, `tools/` und `web/`, mit deiner `mqtt_secrets.py`) auf **beide**
   EV3 laden und starten. Mit Webseite: oben „Web: Roboter oben“, unten „Mitspieler unten“.
   Ohne Webseite: ein EV3 „Spielleiter oben“, der andere „Mitspieler unten“. Die Reihenfolge ist egal,
   der Spielleiter wartet auf den Mitspieler.

**Bedienung:** Hoch/Runter = Menü, Pfeiltasten = Cursor auf dem Spielfeld, Mittlere Taste = bestätigen.

## Fahren und Kalibrieren

Der Roboter fährt **Feld für Feld**: erst auf die Richtung drehen (`turn`), dann geradeaus, bis der
Farbsensor das **schwarze Band** sieht und wieder verlässt. Von der hinteren Bandkante aus fährt er
ein festes Stück bis zur nächsten Feldmitte. Weil jeder Schritt am Band neu ausgerichtet wird,
**summieren sich Fahrfehler nicht auf**; sogar ein leicht versetzter Start wird korrigiert
(das ist getestet).

Die Werte stehen oben in `ev3_robot.py` und müssen zu deinem Roboter passen:

| Konstante | Bedeutung |
|---|---|
| `WHEEL_DIAMETER_MM`, `AXLE_TRACK_MM` | Raddurchmesser und Abstand der Radmitten (für genaue Drehungen) |
| `SENSOR_OFFSET_MM` | wie weit der Farbsensor vor der Radachse sitzt |
| `TAPE_REFLECTION_MAX` | Reflexion in %, unter der der Boden als Band gilt (Boden und Band mit `ColorSensor.reflection()` messen und einen Wert dazwischen wählen) |
| `DRIVE_SPEED_MM_S` | Fahrtempo auf dem Feld |
| `GESTURES` | Bewegungen der Attacken (Gradzahlen so wählen, dass der Roboter das Feld nicht verlässt) |

Findet der Roboter innerhalb eines Feldabstands kein Band (`TAPE_REFLECTION_MAX` falsch oder
Roboter schief), hält er an, statt endlos zu fahren. Drehungen laufen über die Radsensoren und
können mit der Zeit driften; steht der Roboter zu schief, hilft nur zwischendurch gerade stellen.

## Am PC testen (ohne EV3, ohne Broker)

```bash
python -m unittest discover -s tests -t .      # alle Tests (ca. 4 Sekunden; die API-Tests brauchen Flask)
python -m tools.simulate                       # beide Kämpfer spielen zufällig
python -m tools.simulate --human               # den Spielleiter selbst per Tastatur steuern
python -m tools.simulate --human --solo        # selbst gegen den Computergegner spielen
```

In der Konsole werden Felder als `Spalte Zeile` ab 1 eingegeben; das Spielfeld wird als Text gezeichnet
(`O` = du, `X` = Gegner, `+` = erlaubtes Zielfeld).
Die Simulation schickt die Befehle des Mitspielers durch das echte JSON-Protokoll; die Tests spielen
komplette Partien über `mqtt_link.py` gegen einen Broker im Arbeitsspeicher (`tests/fake_mqtt.py`),
lassen die Webseite (`web/pc_mqtt_link.py`) gegen den echten EV3-Code (`ClientLink` + `BodyServer`) spielen,
prüfen die Webschnittstelle und die Balance der 15 Pokémon,
prüfen das Display-Layout und die Fahrlogik gegen eine simulierte `pybricks`-Bibliothek
(`tests/fake_pybricks.py`) und schlagen bei absichtlich eingebauten Fehlern an.

## Der Computergegner

`computer_player.py` ist ein `FighterBody` ohne Hardware und tauscht den Mitspieler-EV3 aus.
Strategie (Werte oben in der Datei einstellbar):

- Unter 35 % HP heilt er mit 70 % Wahrscheinlichkeit und bleibt dafür stehen.
- Sonst läuft er auf das erreichbare Feld, von dem aus er den meisten Schaden anrichten kann
  (ein möglicher Todesstoß zählt besonders); bei Gleichstand rückt er auf den Gegner vor.
- Dort wählt er mit 75 % die stärkste einsetzbare Fähigkeit, sonst eine zufällige.
  Kann er nichts erreichen, wartet er.

Da der Computer keinen Roboter hat, „handelt“ er per Pause (`COMPUTER_ACTION_PAUSE_MS`).
Nach jeder Aktion bleibt das Ergebnis `OUTCOME_PAUSE_MS` lesbar (beides in `config.py`).

## MQTT-Nachrichten

PC und beide Roboter nutzen **ein einziges Topic** (`config.MQTT_TOPIC`), ohne Unterordner. Wer gemeint
ist, steht in der Nachricht: `robot` ist 0 für den oberen, 1 für den unteren Roboter; jeder Roboter
bearbeitet nur seine eigenen Befehle. Befehle gehen vom Spielleiter bzw. der Webseite zum Roboter,
Antworten zurück. Alle Nachrichten sind JSON:

```json
{"session": 4711, "seq": 3, "robot": 1, "command": "walk", "args": [[[0, 350], [-90, 400]]]}
{"session": 4711, "seq": 3, "value": "ok"}
```

Befehle: `ping`, `status`, `choose_destination`, `choose_move`, `walk`, `turn`, `perform`, `result`, `end`.
`walk` überträgt Fahrbefehle als Liste aus `[Drehwinkel in Grad, Abstand zur nächsten Feldmitte in mm]`.

- `session` + `seq` machen jede Nachricht eindeutig: Duplikate (MQTT QoS 1) und veraltete
  Nachrichten werden ignoriert, ein neu gestarteter Spielleiter wird erkannt.
- Der Spielleiter wartet auf jede Antwort (Timeouts in `config.py`), dadurch bleibt der Ablauf
  synchron. Auch das Laufen ist ein Befehl, der erst nach der Ankunft beantwortet wird.
- Läuft auf demselben Broker ein zweites Spiel, muss es ein anderes `MQTT_TOPIC` nutzen.
- Die Befehle `choose_destination` und `choose_move` (Auswahl per EV3-Tasten) braucht nur der
  Spielleiter-EV3; die Webseite entscheidet selbst und schickt dem Roboter nur Status, Fahr- und Aktionsbefehle.

## Architektur

Schichten – jede kennt nur die darunterliegende, Hardware und Netzwerk stecken ganz außen:

```
main.py ── Spielmodus wählen
 ├─ solo_app.py     Gegen Computer: Game mit ComputerBody starten
 ├─ host_app.py     Spielleiter: Mitspieler finden, Game starten
 └─ client_app.py   Roboter für Spielleiter oder Webseite: verbinden, BodyServer bedienen

web/ (läuft am PC, nicht auf dem EV3)
 ├─ server.py       Flask: Seite ausliefern, Klicks annehmen, Stand per Long-Polling melden
 ├─ match.py        Kampf aufbauen und starten, Roboter prüfen
 ├─ hub.py          Anzeigezustand und Ereignisse (hört dem Spiel als GameObserver zu)
 ├─ bodies.py       Körper über die Webseite: Mensch/Computer entscheidet, Roboter optional per MQTT
 ├─ pc_mqtt_link.py PC-Seite der MQTT-Verbindung (paho-mqtt), gleiches Protokoll wie mqtt_link.py
 └─ static/         Oberfläche (HTML, CSS, JavaScript, Schrift)

game.py             Spielablauf (Zug: Laufen, Fähigkeit, Anzeige)  ← reine Logik
game_observer.py    Hooks, über die das Spiel Zuschauer (z. B. die Webseite) informiert
battle.py           Regeln (Zeitleiste, Reichweite, Schaden, Rückstoß) ← reine Logik
board.py            Spielfeld-Geometrie (Felder, Richtungen, Wege)  ← reine Logik
fighter.py roster.py moves.py messages.py status_view.py config.py ← reine Daten/Texte

fighter_body.py     Schnittstelle "Körper eines Kämpfers"
 ├─ computer_player.py  Computergegner (keine Hardware)
 ├─ local_body.py   dieser EV3  → ev3_screen.py, ev3_menu.py, ev3_robot.py
 └─ remote_body.py  anderer EV3 → protocol.py (JSON) → mqtt_link.py → Broker
                                        └─ (Gegenseite) body_server.py → LocalBody
```

Der Kern (`game.py`, `battle.py`, `board.py`) weiß nicht, ob ein Kämpfer ein lokaler EV3, ein EV3 über
MQTT, der Computer oder eine Konsole am PC ist – er spricht nur mit `FighterBody`. Der Roboter kennt
seine Position nicht selbst: Das Spiel schickt ihm fertige Fahrbefehle (Drehwinkel + Abstand).

## Erweitern

| Ziel | Wo |
|---|---|
| Neue Fähigkeit | `moves.py`: Eintrag in `_CATALOG` (Muster, Reichweite, Dauer, Rückstoß); Name in `roster.py` zu einem Kämpfer |
| Kämpfer / Werte ändern, Pokémon ergänzen | `roster.py` (`_POKEMON`); für die Webseite zusätzlich Aussehen in `web/looks.py` |
| Startfeld ändern | `roster.py` (`_START`) |
| Design der Webseite | `web/static/style.css` (Farben und Maße oben in `:root` und `.floor`) |
| Anderes Spielfeld oder andere Maße | `config.py` (`BOARD_COLUMNS`, `BOARD_ROWS`, `FIELD_*`, `TAPE_WIDTH_CM`) |
| Neue Geste oder neuer Sound | Name in `performance.py`, Umsetzung in `ev3_robot.py` (`GESTURES`, `SOUNDS`) |
| Anderer Roboterbau | nur `ev3_robot.py` anpassen |
| Neue Regel (Status, Hindernisse, …) | `battle.py` / `board.py`, Texte in `messages.py` |
| Schlauerer Computergegner | `computer_player.py` (Strategie-Werte oder `choose_*`) |
| Anderer Transport | neue Link-Klasse mit `call(...)` / `wait_for_request()` / `reply(...)` statt `mqtt_link.py` |

Hinweis: Anzeigetexte bitte ohne Umlaute halten (Schriftart des EV3).

## Bekannte Annahmen (auf echter Hardware prüfen)

- **Kampfregeln:** Sie sind eine vereinfachte Anlehnung an South Park (Bewegen, Reichweitenmuster, Rückstoß,
  Zeitleiste). Ohne Ultimates, Statuseffekte und Gegenstände; Zahlen sind Startwerte zum Ausbalancieren.
- **Roboterausrichtung am Start:** Angenommen sind beide Roboter in der Feldmitte und zum Gegner
  gerichtet (Spielleiter oben nach Süden, Mitspieler unten nach Norden). Ändern: `roster.py`.
- **MicroPython-API:** Pybricks-2.x für EV3 (`EV3Brick`, `DriveBase.drive/straight/turn/distance/stop`,
  `ColorSensor.reflection`, `Motor.run_angle(..., wait=False)`, `screen.draw_line/draw_circle/draw_box/draw_text`)
  sowie `umqtt.simple`. Die Tests laufen gegen eine Nachbildung dieser Schnittstellen, nicht gegen die
  echte Bibliothek. Der Code vermeidet f-Strings, `enum`, `dataclasses` und `typing`.
- **Webseite und Roboter:** Bricht man einen Kampf mit Robotern ab, während einer gerade fährt, endet er erst,
  wenn dieser Befehl beantwortet ist (höchstens `WALK_TIMEOUT_MS`). Die Webseite hat keine Wiederverbindung:
  fällt WLAN oder Broker aus, erscheint die Fehlermeldung und der Kampf wird abgebrochen.
  Die Fahrbefehle selbst sind (wie oben) nur am PC getestet; mit echten Robotern wurde die Webseite noch nicht erprobt.
- **Display:** Das Layout geht von ca. 8 × 16 Pixel pro Zeichen aus (10 Zeichen pro Zeile im rechten Bereich).
- **`speaker.beep()`** wird als blockierend für die Tondauer angenommen. Falls nicht, nach jedem `beep`
  in `Ev3Robot._play_tones` ein `wait(duration)` einfügen.
- **Verbindungsabbruch:** Verliert ein EV3 das WLAN oder antwortet nicht mehr, bricht das Spiel nach
  den Timeouts aus `config.py` mit einer Fehlermeldung ab (kein automatischer Wiederaufbau).
