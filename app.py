
import logging
import json
import os
from datetime import datetime

from dotenv import load_dotenv
import paho.mqtt.client as mqtt

from flask import (
    Flask,
    jsonify,
    redirect,
    render_template,
    request,
    session
)

from auth.login import check_login
from database.db import get_connection


app = Flask(__name__)
app.secret_key = "kun-til-udvikling"


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler("wanda.log"),
        logging.StreamHandler(),
    ],
)

load_dotenv()
# --------------------------------------------------
# Grænseværdier
# --------------------------------------------------

MIN_TEMP = 2
MAX_TEMP = 8
MAX_HUMIDITY = 60


# --------------------------------------------------
# MQTT-indstillinger
# --------------------------------------------------

MQTT_BROKER = os.getenv("MQTT_BROKER", "127.0.0.1")
MQTT_PORT = int(os.getenv("MQTT_PORT", "1883"))
MQTT_TOPIC = os.getenv("MQTT_TOPIC", "wanda/test")
MQTT_USER = os.getenv("MQTT_USER")
MQTT_PASSWORD = os.getenv("MQTT_PASSWORD")


# --------------------------------------------------
# Demodata
# --------------------------------------------------



JOURNAL = [
    {
        "time": "2026-11-10 08:15",
        "author": "Sygeplejerske",
        "text": "Medicinboks tjekket, temperatur OK."
    },
    {
        "time": "2026-11-09 09:00",
        "author": "Sygeplejerske",
        "text": "Insulin udleveret, borger har det godt."
    },
]


# --------------------------------------------------
# DATABASE: Gem sensormåling
# --------------------------------------------------

def save_sensor_data(temperature, humidity, reed, uid):
    """Gemmer en ny sensormåling i PostgreSQL."""

    query = """
        INSERT INTO sensordata (
            temperatur,
            luftfugtighed,
            reed,
            rfid_uid
        )
        VALUES (%s, %s, %s, %s)
    """
    with get_connection() as conn:
        conn.execute(query, (temperature, humidity, reed, uid))
        
        logging.info("Sensormåling gemt i PostgreSQL")


# --------------------------------------------------
# DATABASE: Hent seneste sensormåling
# --------------------------------------------------

def get_latest_sensor_data():
    """Henter den seneste sensormåling fra PostgreSQL."""

    query = """
        SELECT
            temperatur,
            luftfugtighed,
            reed,
            rfid_uid,
            maaletidspunkt
        FROM sensordata
        ORDER BY maaletidspunkt DESC, data_id DESC
        LIMIT 1
    """

    with get_connection() as conn:
        result = conn.execute(query).fetchone()

    if result is None:
        return None

    return {
        "temperature": float(result[0]) if result[0] is not None else None,
        "humidity": float(result[1]) if result[1] is not None else None,
        "reed": result[2],
        "uid": result[3],
        "time": result[4].strftime("%H:%M:%S")
        if result[4] else "-"
    }


# --------------------------------------------------
# MQTT: Modtag data fra ESP32
# --------------------------------------------------

def on_connect(client, userdata, flags, rc):

    if rc == 0:
        logging.info("MQTT forbindelse oprettet")

        client.subscribe(MQTT_TOPIC)

        logging.info(
            "Abonnerer på MQTT topic: %s",
            MQTT_TOPIC
        )

    else:
        logging.error(
            "MQTT forbindelse fejlede: %s",
            rc
        )



def on_message(client, userdata, msg):
    try:
        payload = json.loads(msg.payload.decode("utf-8"))

        # Modtag data fra ESP32
        temperature = payload.get("temp")
        humidity = payload.get("hum")
        reed = payload.get("reed")
        uid = payload.get("uid")

        # Konverter værdier
        temperature = float(temperature) if temperature is not None else None
        humidity = float(humidity) if humidity is not None else None
        reed = int(reed) if reed is not None else None

        # Valider data
        if reed not in (None, 0, 1):
            raise ValueError("Ugyldig reed-værdi")

        if temperature is not None and not -50 <= temperature <= 100:
            raise ValueError("Ugyldig temperatur")

        if humidity is not None and not 0 <= humidity <= 100:
            raise ValueError("Ugyldig luftfugtighed")

        # RFID adgangskontrol
        if uid is not None and str(uid).strip():
            check_rfid_access(uid)

        # Gem sensordata
        save_sensor_data(
            temperature,
            humidity,
            reed,
            uid
        )

        logging.info(
            "MQTT modtaget og gemt: Temp=%s, Hum=%s, Reed=%s, UID=%s",
            temperature,
            humidity,
            reed,
            uid
        )

    except (ValueError, TypeError, json.JSONDecodeError) as e:
        logging.error("Ugyldige MQTT-data: %s", e)

    except Exception:
        logging.exception("Fejl ved behandling af MQTT-data")

        
def check_rfid_access(uid):
    query = """
        SELECT
            r.kort_id,
            r.bruger_id,
            r.aktiv,
            b.navn
        FROM rfid_kort r
        LEFT JOIN brugere b
            ON r.bruger_id = b.bruger_id
        WHERE r.kort_unikid = %s
    """

    with get_connection() as conn:
        card = conn.execute(query, (str(uid),)).fetchone()

        if card is None:
            kort_id = str(uid)
            bruger_id = None
            granted = False
            navn = "Ukendt chip"

        else:
            kort_id = str(uid)
            bruger_id = card[1]
            granted = card[2] is True and bruger_id is not None
            navn = card[3] if card[3] else "Ukendt chip"

        insert_query = """
            INSERT INTO adgangslog (
                bruger_id,
                kort_id,
                adgang_godkendt
            )
            VALUES (%s, %s, %s)
        """

        conn.execute(
            insert_query,
            (bruger_id, kort_id, granted)
        )

    logging.info(
        "RFID adgang: UID=%s, bruger=%s, godkendt=%s",
        uid, navn, granted
    )

    return granted


def get_access_log():
    query = """
        SELECT
            a.adgangstidspunkt,
            COALESCE(b.navn, 'Ukendt chip'),
            a.adgang_godkendt,
            a.kort_id
        FROM adgangslog a
        LEFT JOIN brugere b
            ON a.bruger_id = b.bruger_id
        ORDER BY a.adgangstidspunkt DESC, a.log_id DESC
        LIMIT 20
    """

    with get_connection() as conn:
        results = conn.execute(query).fetchall()

    return [
        {
            "time": row[0].strftime("%Y-%m-%d %H:%M:%S") if row[0] else "-",
            "name": row[1],
            "granted": row[2],
            "card_id": row[3]
        }
        for row in results
    ]



# --------------------------------------------------
# MQTT-klient
# --------------------------------------------------

mqtt_client = mqtt.Client()

mqtt_client.on_connect = on_connect
mqtt_client.on_message = on_message


def start_mqtt():

    try:
        mqtt_client.username_pw_set(
            MQTT_USER,
            MQTT_PASSWORD
        )

        mqtt_client.connect_async(
            MQTT_BROKER,
            MQTT_PORT,
            60
        )

        mqtt_client.loop_start()

        logging.info("MQTT klient startet")

    except Exception:
        logging.exception("Kunne ikke starte MQTT")


# --------------------------------------------------
# Adgangskontrol
# --------------------------------------------------

def allowed():
    roles = session.get("role", [])
    return any(role in ("ejer", "sygeplejerske", "projektgruppe") for role in roles)


# --------------------------------------------------
# Forside
# --------------------------------------------------

@app.route("/")
def index():
    return render_template("index.html")


# --------------------------------------------------
# Login
# --------------------------------------------------

@app.route("/login", methods=["GET", "POST"])
def login():

    error = None

    if request.method == "POST":

        username = request.form.get(
            "username", ""
        ).strip().lower()

        password = request.form.get("password", "")

        user = check_login(username, password)

        if user is None:

            error = "Forkert brugernavn eller password"

            logging.warning(
                "Login mislykket: %r",
                username
            )

        elif "substitute" in user["roller"]:

            error = "Afløsere har kun adgang via RFID"

            logging.warning(
                "Afløser forsøgte at logge ind: %r",
                username
            )

        else:

            session["user"] = username
            session["role"] = user["roller"]

            logging.info(
                "Login OK: %s",
                username
            )

            return redirect("/dashboard")

    return render_template(
        "login.html",
        error=error
    )


# --------------------------------------------------
# Logout
# --------------------------------------------------

@app.route("/logout")
def logout():

    logging.info(
        "Logget ud: %s",
        session.get("user")
    )

    session.clear()

    return redirect("/")


# --------------------------------------------------
# Dashboard
# --------------------------------------------------

@app.route("/dashboard")
def dashboard():

    if not allowed():
        return redirect("/login")

    return render_template(
        "dashboard.html",
        user=session["user"],
        access_log=get_access_log(),
        journal=JOURNAL
    )


# --------------------------------------------------
# API: Seneste sensordata fra PostgreSQL
# --------------------------------------------------

@app.route("/api/sensor/latest")
def api_sensor():

    if not allowed():
        return jsonify(error="Ingen adgang"), 403

    try:

        # Hent seneste måling fra databasen
        data = get_latest_sensor_data()

        if data is None:
            return jsonify(
                error="Ingen sensordata i databasen"
            ), 404

        temp = data["temperature"]
        hum = data["humidity"]

        # Beregn status
        data["temperature_ok"] = (
            MIN_TEMP <= temp <= MAX_TEMP
            if temp is not None else None
        )

        data["cooling"] = (
            temp > MAX_TEMP
            if temp is not None else False
        )

        data["open_flap"] = (
            hum > MAX_HUMIDITY
            if hum is not None else False
        )

        return jsonify(data)

    except Exception:
        logging.exception(
            "Fejl ved hentning af sensordata"
        )

        return jsonify(
            error="Kunne ikke hente sensordata"
        ), 500


# --------------------------------------------------
# API: Adgangslog
# --------------------------------------------------

@app.route("/api/access-log")
def api_access_log():

    if not allowed():
        return jsonify(error="Ingen adgang"), 403

    return jsonify(get_access_log())


# --------------------------------------------------
# API: Journal
# --------------------------------------------------

@app.route("/api/journal")
def api_journal():

    if not allowed():
        return jsonify(error="Ingen adgang"), 403

    return jsonify(JOURNAL)


# --------------------------------------------------
# Start program
# --------------------------------------------------

if __name__ == "__main__":

    logging.info("W.A.N.D.A. starter")

    start_mqtt()

    app.run(
        host="0.0.0.0",
        port=5000,
        use_reloader=False
    )
