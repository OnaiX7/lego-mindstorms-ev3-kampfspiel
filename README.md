# EV3 Battle – rundenbasierter Roboterkampf (1 gegen 1)

Ein Pokémon-artiges Kampfspiel für LEGO Mindstorms EV3 (MicroPython), mit einem oder zwei EV3.
Die Roboter kämpfen nicht wirklich: Sie führen **Bewegungen und Sounds** aus.
Treffer, Schaden und HP werden im Programm berechnet und auf dem **Display** jedes
Roboters angezeigt (HP-Balken, HP-Zahlen, aktuelle Aktion).

Zwei Spielmodi, im Startmenü wählbar:

- **Gegen Computer** – ein EV3 genügt. Du bist „Rex“, der Computer spielt „Volt“.
  Kein WLAN und kein Broker nötig.
- **2 EV3** – ein EV3 ist der **Spielleiter** („Rex“, berechnet das Spiel), der andere der
  **Mitspieler** („Volt“). Die beiden sprechen per **WLAN über einen MQTT-Broker** miteinander.
  Jeder Spieler wählt seine Attacke mit den Tasten **seines eigenen** EV3.

> **Stand:** Die Spiellogik, das Nachrichtenprotokoll und die MQTT-Schicht sind am PC getestet
> (47 Unit-Tests, die MQTT-Schicht gegen einen Fake-Broker, plus Simulation). Der EV3-Teil
> (Display, Motoren, echtes WLAN/MQTT) ist **noch nicht auf echter Hardware ausprobiert**.
> Siehe „Bekannte Annahmen" unten.

## Voraussetzungen

Für **Gegen Computer** wird nichts davon gebraucht. Für **2 EV3**:

1. **MQTT-Broker** im selben Netz, z. B. Mosquitto auf einem PC oder Raspberry Pi.
2. **WLAN auf beiden EV3** (WLAN-Stick) – einrichten im EV3-Menü „Wireless and Networks".
   Das Programm verbindet sich nicht selbst mit dem WLAN, nur mit dem Broker.
3. **`umqtt.simple`** muss auf dem EV3 für MicroPython verfügbar sein
   (wie in deinem früheren MQTT-Projekt).

## Einrichten

**Gegen Computer:** Projekt auf den EV3 laden, starten, „Gegen Computer“ wählen. Fertig.

**2 EV3:**

1. In `config.py` die Broker-Adresse eintragen: `MQTT_BROKER_IP`, bei Bedarf `MQTT_BROKER_PORT`
   und `MQTT_TOPIC_BASE`.
2. Zugangsdaten: `mqtt_secrets.example.py` nach **`mqtt_secrets.py`** kopieren und Benutzer/Passwort
   eintragen (ohne Login beide auf `None`). Diese Datei steht in `.gitignore` und landet
   **nie im Repository**.
3. Den **gesamten Ordner** (ohne `tests/` und `tools/`, mit deiner `mqtt_secrets.py`) auf **beide**
   EV3 laden. Auf beiden läuft dasselbe `main.py`.
4. Programm auf beiden EV3 starten und im Menü den Modus wählen:
   - ein EV3 → **2 EV3: Spielleiter**
   - der andere → **2 EV3: Mitspieler**
5. Der Spielleiter wartet, bis sich der Mitspieler per Ping meldet, und startet dann den Kampf.
   Die Reihenfolge, in der die Geräte gestartet werden, ist egal.

**Bedienung:** Hoch/Runter = Auswahl, Mittlere Taste = bestätigen.

**Roboter-Aufbau:** Standard sind zwei Motoren an **Port B (links)** und **Port C (rechts)**.
Ohne Motoren läuft das Spiel trotzdem – es gibt dann nur Sounds.

## Am PC testen (ohne EV3, ohne Broker)

```bash
python -m unittest discover -s tests -t .      # Unit-Tests
python -m tools.simulate                       # beide Kämpfer spielen zufällig
python -m tools.simulate --human               # den Spielleiter selbst per Tastatur steuern
python -m tools.simulate --human --solo        # selbst gegen den Computergegner spielen
```

Die Simulation schickt die Befehle des Mitspielers durch das echte JSON-Protokoll
(`RemoteBody` → `BodyServer`), nur der MQTT-Transport wird ersetzt. Die Tests in
`tests/test_mqtt_link.py` spielen komplette Partien über `mqtt_link.py`
gegen einen Broker im Arbeitsspeicher (`tests/fake_mqtt.py`).

## Der Computergegner

`computer_player.py` ist ein `FighterBody` ohne Hardware und tauscht den Mitspieler-EV3 aus.
Strategie (Werte oben in der Datei einstellbar):

- Unter 35 % HP heilt er mit 70 % Wahrscheinlichkeit (sofern er eine Heilattacke hat).
- Sonst wählt er mit 75 % die Attacke mit dem höchsten erwarteten Schaden (Stärke × Trefferchance),
  mit 25 % eine zufällige Attacke – damit er nicht berechenbar ist.
- Gemessen gewinnt er gegen einen reinen Zufallsspieler in etwa 75 % der Partien.

Da der Computer keinen Roboter hat, „handelt“ er per Pause (`COMPUTER_ACTION_PAUSE_MS`).
Nach jeder Aktion bleibt das Ergebnis `OUTCOME_PAUSE_MS` lesbar (beides in `config.py`).

## MQTT-Nachrichten

Zwei Topics (`config.py`): `<basis>/commands` (Spielleiter → Mitspieler) und
`<basis>/replies` (Mitspieler → Spielleiter). Alle Nachrichten sind JSON:

```json
{"session": 4711, "seq": 3, "command": "status", "args": ["Rex", 80, 100, "Treffer! -20"]}
{"session": 4711, "seq": 3, "value": "ok"}
```

- `session` + `seq` machen jede Nachricht eindeutig: Duplikate (MQTT QoS 1) und veraltete
  Nachrichten werden ignoriert, ein neu gestarteter Spielleiter wird erkannt.
- Der Spielleiter wartet auf jede Antwort (Timeouts in `config.py`), dadurch bleibt der Ablauf
  rundenbasiert und synchron.
- Läuft auf demselben Broker ein zweites Spiel, muss es ein anderes `MQTT_TOPIC_BASE` nutzen.

## Architektur

Schichten – jede kennt nur die darunterliegende, Hardware und Netzwerk stecken ganz außen:

```
main.py ── Spielmodus wählen
 ├─ solo_app.py     Gegen Computer: Game mit ComputerBody starten
 ├─ host_app.py     Spielleiter: Mitspieler finden, Game starten
 └─ client_app.py   Mitspieler: verbinden, BodyServer bedienen

game.py             Spielablauf (Runden, Fragen, Anzeigen)      ← reine Logik
battle.py           Regeln (Treffer, Schaden, Reihenfolge, Sieg) ← reine Logik
fighter.py roster.py moves.py messages.py config.py            ← reine Daten/Texte

fighter_body.py     Schnittstelle "Körper eines Kämpfers"
 ├─ computer_player.py  Computergegner (keine Hardware)
 ├─ local_body.py   dieser EV3  → ev3_screen.py, ev3_menu.py, ev3_robot.py
 └─ remote_body.py  anderer EV3 → protocol.py (JSON) → mqtt_link.py → Broker
                                        └─ (Gegenseite) body_server.py → LocalBody
```

Der Kern (`game.py`, `battle.py`) weiß nicht, ob ein Kämpfer ein lokaler EV3,
ein EV3 über MQTT, der Computer oder eine Konsole am PC ist – er spricht nur mit `FighterBody`.

**Ablauf einer Runde**
1. Beide Kämpfer wählen ihre Attacke (Spieler per Tasten, der Computer automatisch).
2. Sortierung nach `speed` (Gleichstand: Zufall).
3. Pro Aktion: Ansage auf beiden Displays → Roboter führt Bewegung + Sound aus →
   Regeln berechnen das Ergebnis → neuer HP-Stand auf beiden Displays.
4. Sobald ein Kämpfer 0 HP hat, endet der Kampf: „GEWONNEN!" / „VERLOREN..." mit Sound und Geste.

## Erweitern

| Ziel | Wo |
|---|---|
| Neue Attacke | `moves.py`: Eintrag in `_CATALOG`; Name zu einem Kämpfer in `roster.py` hinzufügen |
| Kämpfer / Werte ändern | `roster.py` (`_TEMPLATES`) |
| Neue Geste oder neuer Sound | Name in `performance.py`, Umsetzung in `ev3_robot.py` (`GESTURES`, `SOUNDS`) |
| Anderer Roboterbau (Arme, Greifer…) | nur `ev3_robot.py` anpassen |
| Neue Regel (Status, Block, Typen) | `battle.py`, Texte in `messages.py` |
| Anderer Transport | neue Link-Klasse mit `call(...)` / `wait_for_request()` / `reply(...)` statt `mqtt_link.py` |
| Schlauerer / anderer Computergegner | `computer_player.py` (Strategie-Werte oder `choose_move`) |

Hinweis: Anzeigetexte bitte ohne Umlaute halten (Schriftart des EV3).

## Bekannte Annahmen (auf echter Hardware prüfen)

- **MicroPython-API**: Das Projekt nutzt die Pybricks-2.x-API für EV3 (`EV3Brick`,
  `Motor.run_angle(..., wait=False)`, `screen.draw_box/draw_text`) sowie `umqtt.simple`
  (`MQTTClient`, `set_callback`, `connect`, `subscribe`, `publish(qos=1)`, `check_msg`).
  Der Code vermeidet f-Strings, `enum`, `dataclasses` und `typing`.
- **`speaker.beep()`** wird als blockierend für die Tondauer angenommen.
  Falls nicht, nach jedem `beep` in `Ev3Robot._play_tones` ein `wait(duration)` einfügen.
- **Verbindungsabbruch**: Verliert ein EV3 das WLAN oder antwortet nicht mehr, bricht das Spiel
  nach den Timeouts aus `config.py` mit einer Fehlermeldung ab (kein automatischer Wiederaufbau).
- **Gesten**: Gradzahlen/Tempo in `GESTURES` sind Startwerte und hängen vom Roboterbau ab.
