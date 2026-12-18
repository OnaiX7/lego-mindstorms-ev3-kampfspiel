"""Vorlage für deine lokalen MQTT-Einstellungen.

Kopiere diese Datei nach `mqtt_secrets.py` und trage deine Werte ein.
`mqtt_secrets.py` steht in .gitignore und wird nie hochgeladen. Sie gehört in den
Projektordner auf dem PC und auf jeden EV3; jeder EV3 darf einen eigenen Benutzer haben.
Alles hier überschreibt die Standardwerte aus `config.py`.
"""

MQTT_BROKER_IP = "192.168.0.10"    # IP-Adresse des Brokers
MQTT_BROKER_PORT = 1883
MQTT_TOPIC_BASE = "ev3kampfspiel"  # darunter liegen .../roboter1/... und .../roboter2/...
MQTT_USERNAME = "dein-benutzername"  # ohne Login beide auf None setzen
MQTT_PASSWORD = "dein-passwort"
