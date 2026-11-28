# W.A.N.D.A. – Gruppe 1B, E2025

Intelligent medicinskab til hjemmeplejen. Skabet åbnes med et RFID-kort, og temperatur, luftfugtighed og dørens status bliver gemt, så de kan ses på en hjemmeside.

```
ESP32 (sensorer) --MQTT--> Mosquitto (Pi) --> mqtt_receiver.py --> PostgreSQL --> hjemmeside (app.py)
```

- **ESP32 01** (`esp_01/`) læser RFID-kort, temperatur, luftfugtighed og dørkontakt og sender dem til Pi'en hvert 5. sekund.
- **ESP32 03** (`esp_03/`) styrer solenoid, servo, køler og display.
- **Raspberry Pi** kører Mosquitto, PostgreSQL og hjemmesiden.
- **Hjemmesiden** viser temperatur, luftfugtighed, hvem der sidst åbnede skabet, adgangsloggen og journalen. Man skal logge ind.

## Roller

| Rolle | Adgang |
|---|---|
| Ejer | Hjemmesiden |
| Sygeplejerske | Hjemmesiden |
| Projektgruppe | Hjemmesiden og databaseoversigten |
| Afløser | Kun RFID-kort, ingen hjemmeside |

## Mapper

| Mappe / fil | Indhold |
|---|---|
| `app.py` | Webserver og API |
| `mqtt_reciever.py` | Modtager data fra ESP32 og gemmer dem i databasen |
| `create_user.py` | Opretter en ny bruger med en rolle |
| `password_rules.py` | Krav til adgangskoder |
| `auth/` | Login, tokens og roller |
| `database/` | Databaseforbindelse og `schema.sql` |
| `esp01/`, `esp03/` | Kode til ESP32 (MicroPython) |
| `templates/`, `static/` | Hjemmesidens sider og design |
| `tests/` | Tests med pytest |


## Tests

```
uv run pytest
```

## Adgangskoder

`.env` og `secrets.py` ligger ikke på GitHub. De står i `.gitignore` og findes kun lokalt på Pi'en og ESP32'erne. Eksempelfilerne viser, hvad der skal stå i dem.
