# EV3 Battle – rundenbasierter Roboterkampf

Ein Pokémon-artiges Kampfspiel für LEGO Mindstorms EV3 (MicroPython).
Die Roboter kämpfen nicht wirklich: Sie führen **Bewegungen und Sounds** aus.
Treffer, Schaden und HP werden im Programm berechnet und auf dem **Display** jedes
Roboters angezeigt (HP-Balken, HP-Zahlen, aktuelle Aktion).
Die EV3 sprechen per **WLAN über einen MQTT-Broker** miteinander.

- **1 gegen 1** → 2 EV3
- **2 gegen 2** → 4 EV3 (Team A: Slot 0 + 1, Team B: Slot 2 + 3)
- Jeder Spieler wählt seine Attacke mit den Tasten **seines eigenen** EV3.

> **Stand:** Die Spiellogik, das Nachrichtenprotokoll und die MQTT-Schicht sind am PC getestet
> (36 Unit-Tests, die MQTT-Schicht gegen einen Fake-Broker, plus Simulation). Der EV3-Teil
> (Display, Motoren, echtes WLAN/MQTT) ist **noch nicht auf echter Hardware ausprobiert**.
> Siehe „Bekannte Annahmen" unten.

## Voraussetzungen

1. **MQTT-Broker** im selben Netz, z. B. Mosquitto auf einem PC oder Raspberry Pi.
2. **WLAN auf jedem EV3** (WLAN-Stick) – einrichten im EV3-Menü „Wireless and Networks".
   Das Programm verbindet sich nicht selbst mit dem WLAN, nur mit dem Broker.
3. **`umqtt.simple`** muss auf dem EV3 für MicroPython verfügbar sein
   (wie in deinem früheren MQTT-Projekt).

## Einrichten

1. In `config.py` die Broker-Adresse eintragen: `MQTT_BROKER_IP`, bei Bedarf `MQTT_BROKER_PORT`
   und `MQTT_TOPIC_BASE`.
2. Zugangsdaten: `mqtt_secrets.example.py` nach **`mqtt_secrets.py`** kopieren und Benutzer/Passwort
   eintragen (ohne Login beide auf `None`). Diese Datei steht in `.gitignore` und landet
   **nie im Repository**.
3. Den **gesamten Ordner** (ohne `tests/` und `tools/`, mit deiner `mqtt_secrets.py`) auf **jeden**
   EV3 laden. Auf allen Geräten läuft dasselbe `main.py`.
4. Programm auf allen EV3 starten und im Menü die Rolle wählen:
   - ein EV3 → **Spielleiter**, danach Modus (1 gegen 1 / 2 gegen 2)
   - die anderen → **Mitspieler** und ihren Platz (Spieler 2, 3, 4) – jeder Platz nur einmal
5. Der Spielleiter wartet, bis sich jeder Platz per Ping meldet. Die Reihenfolge, in der die
   Geräte gestartet werden, ist egal.

**Bedienung:** Hoch/Runter = Auswahl, Mittlere Taste = bestätigen.

**Roboter-Aufbau:** Standard sind zwei Motoren an **Port B (links)** und **Port C (rechts)**.
Ohne Motoren läuft das Spiel trotzdem – es gibt dann nur Sounds.

## Am PC testen (ohne EV3, ohne Broker)

```bash
python -m unittest discover -s tests -t .      # Unit-Tests
python -m tools.simulate                       # 1 gegen 1, alle spielen zufällig
python -m tools.simulate --team-size 2         # 2 gegen 2
python -m tools.simulate --human               # Slot 0 selbst per Tastatur steuern
```

Die Simulation schickt die Befehle der Slots 1–3 durch das echte JSON-Protokoll
(`RemoteBody` → `BodyServer`), nur der MQTT-Transport wird ersetzt. Die Tests in
`tests/test_mqtt_link.py` spielen sogar ein komplettes 2-gegen-2 über `mqtt_link.py`
gegen einen Broker im Arbeitsspeicher (`tests/fake_mqtt.py`).

## MQTT-Nachrichten

Zwei Topics (`config.py`): `<basis>/commands` (Spielleiter → Mitspieler) und
`<basis>/replies` (Mitspieler → Spielleiter). Alle Nachrichten sind JSON:

```json
{"session": 4711, "seq": 3, "receiver": 2, "command": "status", "args": ["Rex", 80, 100, "Treffer! -20"]}
{"session": 4711, "seq": 3, "sender": 2, "value": "ok"}
```

- `receiver` ist der Slot des Mitspielers oder `"all"` (Spielende).
- `session` + `seq` machen jede Nachricht eindeutig: Duplikate (MQTT QoS 1) und veraltete
  Nachrichten werden ignoriert, ein neu gestarteter Spielleiter wird erkannt.
- Der Spielleiter wartet auf jede Antwort (Timeouts in `config.py`), dadurch bleibt der Ablauf
  rundenbasiert und synchron.

## Architektur

Schichten – jede kennt nur die darunterliegende, Hardware und Netzwerk stecken ganz außen:

```
main.py ── Rolle wählen
 ├─ host_app.py     Spielleiter: Modus wählen, Spieler finden, Game starten
 └─ client_app.py   Mitspieler: verbinden, BodyServer bedienen

game.py             Spielablauf (Runden, Fragen, Anzeigen)      ← reine Logik
battle.py           Regeln (Treffer, Schaden, Reihenfolge, Sieg) ← reine Logik
fighter.py roster.py moves.py messages.py config.py            ← reine Daten/Texte

fighter_body.py     Schnittstelle "Körper eines Kämpfers"
 ├─ local_body.py   dieser EV3  → ev3_screen.py, ev3_menu.py, ev3_robot.py
 └─ remote_body.py  anderer EV3 → protocol.py (JSON) → mqtt_link.py → Broker
                                        └─ (Gegenseite) body_server.py → LocalBody
```

Der Kern (`game.py`, `battle.py`) weiß nicht, ob ein Kämpfer ein lokaler EV3,
ein EV3 über MQTT oder eine Konsole am PC ist – er spricht nur mit `FighterBody`.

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
| Anderer Transport | neue Link-Klasse mit `call(...)` / `wait_for_request()` / `reply(...)` statt `mqtt_link.py` |
| Computergegner | neue Klasse von `FighterBody` ableiten, die `choose_move` automatisch beantwortet |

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
