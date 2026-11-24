# W.A.N.D.A. Gruppe 1B E2025

Intelligent medicinskab

ESP32 (sensorer) --MQTT--> Mosquitto (Pi) --> mqtt_modtager.py --> PostgreSQL --> hjemmeside (app.py)

- ESP32 (`esp01/`) læser RFID-kort, temperatur, fugt og dørkontakt og sender dem til Pi'en hvert 5. sekund.
- Raspberry Pi kører Mosquitto, databasen og hjemmesiden.
- Hjemmesiden viser temperatur, fugt, hvem der sidst åbnede skabet og adgangsloggen. Man skal logge ind.

## Roller

| Rolle | Adgang |

| ejer | hjemmesiden |
| sygeplejerske | hjemmesiden |
| projektgruppe | hjemmesiden og databasen |
| afløser | kun RFID-kort, ingen hjemmeside |

## Mapper

| Sti | Indhold |

| `app.py` | Webserver og API |
| `mqtt_modtager.py` | Modtager data fra ESP32 og gemmer dem |
| `auth/` | Login, tokens og roller |
| `database/` | Databaseforbindelse, `schema.sql` og `.env` |
| `esp01/` | Kode til ESP32 (MicroPython) |
| `templates/`, `static/` | Hjemmesidens sider og design |
