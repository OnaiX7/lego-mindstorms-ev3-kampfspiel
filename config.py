"""Zentrale Konstanten des Spiels (bewusst ohne Hardware-Importe)."""

# --- Spielfeld (Ansicht von oben, wie auf der Skizze) ---
BOARD_COLUMNS = 4
BOARD_ROWS = 6
# Freie Fläche eines Feldes zwischen den Klebebändern. ANNAHME: 35 cm von links
# nach rechts, 30 cm von oben nach unten. Bei Bedarf einfach tauschen.
FIELD_WIDTH_CM = 35
FIELD_DEPTH_CM = 30
TAPE_WIDTH_CM = 5  # Breite des schwarzen Klebebands

# --- Kampfregeln ---
DAMAGE_VARIANCE = 3   # Schaden schwankt um +/- diesen Wert
MIN_DAMAGE = 1
WALL_DAMAGE = 8       # Zusatzschaden pro Feld, um das ein Rückstoß an die Wand knallt
TIME_SCALE = 100      # Zeitleiste: Wartezeit = Verzögerung * TIME_SCALE // Tempo
WAIT_DELAY = 6        # Verzögerung, wenn ein Kämpfer nur "Warten" wählt

# --- MQTT (WLAN) ---
# Diese Werte lassen sich in der lokalen Datei mqtt_secrets.py überschreiben (siehe unten),
# damit sich config.py bei Updates nicht ändert.
try:
    import mqtt_secrets as _local
except ImportError:
    _local = None


SECRETS_FOUND = _local is not None  # Gibt es eine lokale mqtt_secrets.py neben dem Programm?


def _setting(name, default):
    return getattr(_local, name, default)


MQTT_BROKER_IP = _setting("MQTT_BROKER_IP", "192.168.0.10")  # IP-Adresse des MQTT-Brokers im eigenen Netz
MQTT_BROKER_PORT = _setting("MQTT_BROKER_PORT", 1883)
# Ein einziges Topic für alles: PC und beide Roboter senden und empfangen darauf. Wer gemeint ist,
# steht in der Nachricht (siehe protocol.py). Früherer Name der Einstellung: MQTT_TOPIC_BASE.
MQTT_TOPIC = _setting("MQTT_TOPIC", _setting("MQTT_TOPIC_BASE", "ev3kampfspiel"))
# Anzeigenamen der beiden Roboter auf der Webseite (oberes bzw. unteres Kreuz); in mqtt_secrets.py änderbar.
ROBOT_NAMES = tuple(_setting("ROBOT_NAMES", ("oben", "unten")))
PLAYER_SLOT = 1  # Im Modus "2 EV3" ist der Mitspieler-Roboter der Kämpfer mit diesem Slot



# Zugangsdaten stehen NICHT im Repository, sondern in der lokalen Datei
# mqtt_secrets.py (Vorlage: mqtt_secrets.example.py). Ohne Datei: kein Login.
MQTT_USERNAME = _setting("MQTT_USERNAME", None)
MQTT_PASSWORD = _setting("MQTT_PASSWORD", None)

# --- Zeiten in Millisekunden ---
POLL_INTERVAL_MS = 20
PING_TIMEOUT_MS = 5000
REPLY_TIMEOUT_MS = 15000
WALK_TIMEOUT_MS = 60000     # Der Mitspieler-Roboter darf so lange laufen
CHOICE_TIMEOUT_MS = 120000  # So lange darf ein Spieler für eine Auswahl brauchen
OUTCOME_PAUSE_MS = 1500           # So lange bleibt das Ergebnis einer Aktion lesbar
COMPUTER_ACTION_PAUSE_MS = 1200   # "Handlungszeit" des Computers (hat keinen Roboter)
ERROR_DISPLAY_MS = 5000
