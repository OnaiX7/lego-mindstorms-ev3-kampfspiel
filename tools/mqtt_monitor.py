"""Zeigt, was über den MQTT-Broker läuft: Hilfe, wenn "Roboter prüfen" keine Antwort bekommt.

Aufruf am PC (im Projektordner):  python -m tools.mqtt_monitor [--broker IP]

Das Programm meldet sich mit den Einstellungen aus config.py / mqtt_secrets.py an und
hört auf alle Themen unterhalb der Topic-Basis. Dann klickst du auf der Webseite auf
"Roboter prüfen" oder startest ein Programm auf dem EV3 und siehst:
  - Kommt der Befehl der Webseite beim Broker an? (".../commands" mit "ping")
  - Antwortet der Roboter? (".../replies")
Siehst du Befehle, aber keine Antworten, läuft der EV3 nicht im richtigen Menüpunkt oder hat
eine andere Topic-Basis. Siehst du gar nichts, passen Broker, Login oder Rechte nicht.
"""

import argparse
import time

import config
from web.pc_mqtt_link import create_paho_client


def main():
    parser = argparse.ArgumentParser(description="MQTT-Verkehr des Kampfspiels anzeigen")
    parser.add_argument("--broker", default=config.MQTT_BROKER_IP)
    parser.add_argument("--port", type=int, default=config.MQTT_BROKER_PORT)
    arguments = parser.parse_args()

    topic = config.MQTT_TOPIC_BASE + "/#"
    print("Broker: {}:{}   Login: {}   Thema: {}".format(
        arguments.broker, arguments.port, config.MQTT_USERNAME or "(keiner)", topic))

    client = create_paho_client("pc-kampfspiel-monitor")
    if config.MQTT_USERNAME is not None:
        client.username_pw_set(config.MQTT_USERNAME, config.MQTT_PASSWORD)

    def on_connect(client, userdata, flags, reason, *extra):
        failed = reason.is_failure if hasattr(reason, "is_failure") else reason != 0
        if failed:
            print("Anmeldung abgelehnt:", reason, "(Benutzername/Passwort prüfen)")
            return
        print("Verbunden. Warte auf Nachrichten (Strg+C beendet) ...")
        client.subscribe(topic, qos=1)

    def on_subscribe(client, userdata, mid, granted, *extra):
        codes = [getattr(code, "value", code) for code in granted]
        if any(code == 128 for code in codes):
            print("Der Broker erlaubt dir dieses Thema NICHT (Zugriffsrechte).")

    def on_message(client, userdata, message):
        print("{}  {}  {}".format(time.strftime("%H:%M:%S"), message.topic, message.payload.decode("utf-8", "replace")))

    client.on_connect = on_connect
    client.on_subscribe = on_subscribe
    client.on_message = on_message
    try:
        client.connect(arguments.broker, arguments.port, 30)
    except OSError as error:
        print("Broker nicht erreichbar:", error)
        return
    try:
        client.loop_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
