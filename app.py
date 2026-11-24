
import logging
import json
import os
from datetime import datetime

from apiflask import APIFlask
from flask import jsonify, redirect, render_template, request

from auth.login import check_login
from auth.tokens import auth, create_token

from psycopg import sql
from database.db import get_connection


# ---------- Opsætning ----------
app = APIFlask(__name__)


# Logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.FileHandler("wanda.log"), logging.StreamHandler()],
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

# ---------- Database ----------
# Her gemmes bl.a. MQTT- og sensordata, som hjemmesiden henter igen.
# Tabeller, der skal vises på databaseoversigten
DATABASE_TABLES = {
    "brugere": [
        "bruger_id", "navn", "brugernavn", "oprettet_dato"
    ],
    "roller": [
        "rolle_id", "rolle_navn"
    ],
    "brugerroller": [
        "bruger_id", "rolle_id"
    ],
    "borgere": [
        "borger_id", "navn"
    ],
    "medicinskabe": [
        "borger_id", "skab_navn",
        "min_temperatur", "maks_temperatur"
    ],
    "rfid_kort": [
        "kort_id", "bruger_id", "aktiv"
    ],
    "adgangslog": [
        "log_id", "bruger_id",
        "adgang_godkendt", "adgangstidspunkt"
    ],
    "sensordata": [
        "data_id", "temperatur",
        "luftfugtighed", "maaletidspunkt"
    ],
    "journal": [
        "journal_id", "borger_id", "bruger_id",
        "oprettet_dato"
    ]
}


# Samler kolonner, primær- og fremmednøgler og eksempelrækker for alle tabellerne
def get_database_overview():
    overview = []

    with get_connection() as conn:

        for table, preview_columns in DATABASE_TABLES.items():


            columns_query = """
                SELECT
                    column_name,
                    data_type,
                    is_nullable
                FROM information_schema.columns
                WHERE table_schema = 'public'
                AND table_name = %s
                ORDER BY ordinal_position
            """

            columns = conn.execute(
                columns_query, (table,)
            ).fetchall()

            # Hent primærnøgler
            pk_query = """
                SELECT kcu.column_name
                FROM information_schema.table_constraints tc
                JOIN information_schema.key_column_usage kcu
                    ON tc.constraint_name = kcu.constraint_name
                    AND tc.table_schema = kcu.table_schema
                WHERE tc.constraint_type = 'PRIMARY KEY'
                AND tc.table_schema = 'public'
                AND tc.table_name = %s
            """

            primary_keys = {
                row[0] for row in conn.execute(
                    pk_query, (table,)
                ).fetchall()
            }

            # Hent fremmednøgler
            fk_query = """
                SELECT
                    kcu.column_name,
                    ccu.table_name,
                    ccu.column_name
                FROM information_schema.table_constraints tc
                JOIN information_schema.key_column_usage kcu
                    ON tc.constraint_name = kcu.constraint_name
                    AND tc.table_schema = kcu.table_schema
                JOIN information_schema.constraint_column_usage ccu
                    ON tc.constraint_name = ccu.constraint_name
                    AND tc.table_schema = ccu.table_schema
                WHERE tc.constraint_type = 'FOREIGN KEY'
                AND tc.table_schema = 'public'
                AND tc.table_name = %s
            """

            foreign_keys = conn.execute(
                fk_query, (table,)
            ).fetchall()

            # Hent maksimalt fem dataeksempler
            query = sql.SQL("SELECT {} FROM {} LIMIT 5").format(
                sql.SQL(", ").join(
                    sql.Identifier(column)
                    for column in preview_columns
                ),
                sql.Identifier(table)
            )

            cursor = conn.execute(query)

            rows = []

            for row in cursor.fetchall():
                row_data = {}

                for column, value in zip(preview_columns, row):
                    if hasattr(value, "isoformat"):
                        value = value.isoformat()
                    elif value is not None and not isinstance(
                        value, (str, int, float, bool)
                    ):
                        value = str(value)

                    row_data[column] = value

                rows.append(row_data)

            overview.append({
                "table": table,
                "columns": [
                    {
                        "name": col[0],
                        "type": col[1],
                        "nullable": col[2],
                        "primary_key": col[0] in primary_keys,
                        "foreign_key": [
                            {
                                "table": fk[1],
                                "column": fk[2]
                            }
                            for fk in foreign_keys
                            if fk[0] == col[0]
                        ]
                    }
                    for col in columns
                ],
                "rows": rows
            })

    return overview


# Henter de seneste RFID-registreringer fra tabellen adgangslog
def get_access_log():
    query = """
        SELECT a.adgangstidspunkt, b.navn, a.adgang_godkendt
        FROM adgangslog a
        LEFT JOIN brugere b ON a.bruger_id = b.bruger_id
        ORDER BY a.adgangstidspunkt DESC
        LIMIT 50
    """

    with get_connection() as conn:
        rows = conn.execute(query).fetchall()

    return [
        {
            "time": tidspunkt.strftime("%Y-%m-%d %H:%M"),
            "name": navn or "Ukendt chip",
            "granted": godkendt,
        }
        for tidspunkt, navn, godkendt in rows
    ]


# Henter den seneste godkendte adgang (hvem der sidst kom ind i medicinskabet)
def get_last_access():
    query = """
        SELECT a.adgangstidspunkt, b.navn
        FROM adgangslog a
        JOIN brugere b ON a.bruger_id = b.bruger_id
        WHERE a.adgang_godkendt = true
        ORDER BY a.adgangstidspunkt DESC
        LIMIT 1
    """

    with get_connection() as conn:
        row = conn.execute(query).fetchone()

    if row is None:
        return None

    tidspunkt, navn = row
    return {"time": tidspunkt.strftime("%Y-%m-%d %H:%M"), "name": navn}


# Gemmer en RFID-scanning i adgangslog og returnerer True, hvis adgangen er godkendt.
# Kaldes fra den kode, der modtager scanningen fra ESP32'eren (MQTT).
def register_rfid_scan(kort_unikid):
    with get_connection() as conn:
        row = conn.execute(
            "SELECT bruger_id FROM rfid_kort WHERE kort_unikid = %s AND aktiv = true",
            (kort_unikid,),
        ).fetchone()

        # Godkendt kræver et aktivt kort, der hører til en bruger
        bruger_id = row[0] if row else None
        godkendt = bruger_id is not None

        conn.execute(
            "INSERT INTO adgangslog (bruger_id, kort_id, adgang_godkendt) VALUES (%s, %s, %s)",
            (bruger_id, kort_unikid, godkendt),
        )

    logging.info("RFID-scanning: bruger_id=%s godkendt=%s", bruger_id, godkendt)
    return godkendt


# Henter den seneste måling fra tabellen sensordata
# (rækker uden temperatur og luftfugtighed, fx ren RFID-data, springes over)
def get_latest_sensor():
    query = """
        SELECT temperatur, luftfugtighed, maaletidspunkt
        FROM sensordata
        WHERE temperatur IS NOT NULL
        AND luftfugtighed IS NOT NULL
        ORDER BY maaletidspunkt DESC
        LIMIT 1
    """

    with get_connection() as conn:
        row = conn.execute(query).fetchone()

    if row is None:
        return None

    temperatur, luftfugtighed, tidspunkt = row
    return {
        "temperature": float(temperatur),
        "humidity": float(luftfugtighed),
        "time": tidspunkt.strftime("%H:%M:%S") if tidspunkt else "-",
    }


# Henter de seneste journalnotater fra tabellen journal
def get_journal():
    query = """
        SELECT j.oprettet_dato, b.navn, j.journalnotat
        FROM journal j
        LEFT JOIN brugere b ON j.bruger_id = b.bruger_id
        ORDER BY j.oprettet_dato DESC
        LIMIT 50
    """

    with get_connection() as conn:
        rows = conn.execute(query).fetchall()

    return [
        {
            "time": tidspunkt.strftime("%Y-%m-%d %H:%M") if tidspunkt else "-",
            "author": navn or "Ukendt",
            "text": notat,
        }
        for tidspunkt, navn, notat in rows
    ]


# ---------- Sider og login ----------
# Forside
@app.get("/")
def index():
    return render_template("index.html")


# --------------------------------------------------
# Login
# --------------------------------------------------

# Login
@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "GET":
        return render_template("login.html")

    data = request.get_json(silent=True) or {}

    brugernavn = data.get("brugernavn", "").strip()
    adgangskode = data.get("adgangskode", "")

    user = check_login(brugernavn, adgangskode)

    if user is None:
        return jsonify(
            message="Forkert brugernavn eller adgangskode."
        ), 401

    token = create_token(user["bruger_id"])

    return jsonify({
        "token": token,
        "token_type": "Bearer"
    })


# Logout
@app.get("/logout")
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
    logging.info("Logget ud: %s", session.get("user"))
    session.clear()
    return redirect("/")


# --------------------------------------------------
# Dashboard
# --------------------------------------------------

# --------------------------------------------------
# Dashboard
# --------------------------------------------------

# Dashboard
@app.get("/dashboard")
def dashboard():
    return render_template("dashboard.html")


# ---------- API (kræver login og rolle) ----------
# Brugeroplysninger
@app.get("/api/me")
@app.auth_required(auth, roles=[
    "ejer",
    "sygeplejerske",
    "afloeser",
    "projektgruppe"
])
def api_me():
    user = auth.current_user

    return jsonify(
        navn=user["navn"],
        brugernavn=user["brugernavn"],
        roller=user["roller"]
    )


# Seneste sensordata
@app.get("/api/sensor/latest")
@app.auth_required(auth, roles=[
    "ejer",
    "sygeplejerske",
    "afloeser",
    "projektgruppe"
])
def api_sensor():
    data = get_latest_sensor()

    # Ingen målinger i databasen endnu
    if data is None:
        return jsonify(
            temperature=None, humidity=None, time="-",
            temperature_ok=False, cooling=False, open_flap=False
        )

    data["temperature_ok"] = MIN_TEMP <= data["temperature"] <= MAX_TEMP
    data["cooling"] = data["temperature"] > MAX_TEMP
    data["open_flap"] = data["humidity"] > MAX_HUMIDITY

    return jsonify(data)


# RFID adgangslog
@app.get("/api/access-log")
@app.auth_required(auth, roles=[
    "ejer",
    "sygeplejerske",
    "projektgruppe"
])
def api_access_log():
    return jsonify(get_access_log())


# Hvem åbnede medicinskabet sidst
@app.get("/api/access-log/last")
@app.auth_required(auth, roles=[
    "ejer",
    "sygeplejerske",
    "projektgruppe"
])
def api_last_access():
    return jsonify(get_last_access() or {})

# Journal
@app.get("/api/journal")
@app.auth_required(auth, roles=[
    "ejer",
    "sygeplejerske",
    "afloeser",
    "projektgruppe"
])
def api_journal():
    return jsonify(get_journal())


# Databaseoversigt
@app.get("/database")
def database():
    return render_template("database.html")

# Databaseoversigt - kun ejer og projektgruppe
@app.get("/api/database")
@app.auth_required(auth, roles=["projektgruppe"])
def api_database():
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT
                    c.table_name,
                    c.column_name,
                    c.data_type,
                    ccu.table_name AS foreign_table,
                    ccu.column_name AS foreign_column
                FROM information_schema.columns c
                LEFT JOIN information_schema.key_column_usage kcu
                    ON c.table_schema = kcu.table_schema
                    AND c.table_name = kcu.table_name
                    AND c.column_name = kcu.column_name
                LEFT JOIN information_schema.constraint_column_usage ccu
                    ON kcu.constraint_name = ccu.constraint_name
                    AND kcu.constraint_schema = ccu.constraint_schema
                WHERE c.table_schema = 'public'
                ORDER BY c.table_name, c.ordinal_position;
            """)

            tables = {}

            for row in cur.fetchall():
                table, column, datatype, foreign_table, foreign_column = row

                if table not in tables:
                    tables[table] = {
                        "table": table,
                        "columns": []
                    }

                tables[table]["columns"].append({
                    "name": column,
                    "type": datatype,
                    "primary_key": False,
                    "foreign_key": (
                        [f"{foreign_table}.{foreign_column}"]
                        if foreign_table else []
                    )
                })

    return jsonify(list(tables.values()))


# --------------------------------------------------
# Start program
# --------------------------------------------------

if __name__ == "__main__":
    logging.info("W.A.N.D.A. starter")
    threading.Thread(target=sensor_loop, daemon=True).start()
    app.run(host="0.0.0.0", port=5000)