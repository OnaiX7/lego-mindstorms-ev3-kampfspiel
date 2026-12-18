"""Zentrale Konstanten des Spiels (bewusst ohne Hardware-Importe)."""

# --- Kampfregeln ---
DAMAGE_VARIANCE = 3  # Schaden schwankt um +/- diesen Wert
MIN_DAMAGE = 1

# --- MQTT (WLAN) ---
MQTT_BROKER_IP = "192.168.0.10"  # IP-Adresse des MQTT-Brokers im eigenen Netz
MQTT_BROKER_PORT = 1883
MQTT_TOPIC_BASE = "ev3kampfspiel"
COMMAND_TOPIC = MQTT_TOPIC_BASE + "/commands"  # Spielleiter -> Mitspieler
REPLY_TOPIC = MQTT_TOPIC_BASE + "/replies"     # Mitspieler -> Spielleiter

# Zugangsdaten stehen NICHT im Repository, sondern in der lokalen Datei
# mqtt_secrets.py (Vorlage: mqtt_secrets.example.py). Ohne Datei: kein Login.
try:
    from mqtt_secrets import MQTT_USERNAME, MQTT_PASSWORD
except ImportError:
    MQTT_USERNAME = None
    MQTT_PASSWORD = None

# --- Zeiten in Millisekunden ---
POLL_INTERVAL_MS = 20
PING_TIMEOUT_MS = 5000
REPLY_TIMEOUT_MS = 15000
CHOICE_TIMEOUT_MS = 120000  # So lange darf ein Spieler für eine Auswahl brauchen
OUTCOME_PAUSE_MS = 1500           # So lange bleibt das Ergebnis einer Aktion lesbar
COMPUTER_ACTION_PAUSE_MS = 1200   # "Handlungszeit" des Computers (hat keinen Roboter)
ERROR_DISPLAY_MS = 5000
