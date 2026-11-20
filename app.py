
import logging
import random
import threading
import time
from datetime import datetime

from apiflask import APIFlask
from flask import jsonify, redirect, render_template, request

from auth.login import check_login
from auth.tokens import auth, create_token

from psycopg import sql
from database.db import get_connection


app = APIFlask(__name__)





# Logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler("wanda.log"),
        logging.StreamHandler()
    ],
)


# Grænseværdier fake tal skal ændres
MIN_TEMP = 2
MAX_TEMP = 8
MAX_HUMIDITY = 60


# Demodata skal ændres
ACCESS_LOG = [
    {"time": "2026-11-10 15:03", "name": "Ukendt chip", "granted": False},
    {"time": "2026-11-10 12:40", "name": "Afløser (chip 2)", "granted": True},
    {"time": "2026-11-10 08:12", "name": "Sygeplejerske (chip 1)", "granted": True},
]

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


# Falsk sensor, der kører i sin egen tråd
latest = {
    "temperature": 5,
    "humidity": 45,
    "time": "-"
}

lock = threading.Lock()


def sensor_loop():
    while True:
        with lock:
            latest["temperature"] = round(random.uniform(3, 9), 1)
            latest["humidity"] = round(random.uniform(40, 70), 1)
            latest["time"] = datetime.now().strftime("%H:%M:%S")

        time.sleep(3)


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
        "skab_id", "borger_id", "skab_navn",
        "min_temperatur", "maks_temperatur"
    ],
    "rfid_kort": [
        "kort_id", "bruger_id", "aktiv"
    ],
    "adgangslog": [
        "log_id", "skab_id", "bruger_id",
        "adgang_godkendt", "adgangstidspunkt"
    ],
    "sensordata": [
        "data_id", "skab_id", "temperatur",
        "luftfugtighed", "maaletidspunkt"
    ],
    "journal": [
        "journal_id", "borger_id", "bruger_id",
        "oprettet_dato"
    ]
}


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





# Forside
@app.get("/")
def index():
    return render_template("index.html")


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
def logout():
    return jsonify(
        message="Logget ud."
    )


# Dashboard
@app.get("/dashboard")
def dashboard():
    return render_template("dashboard.html")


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
    with lock:
        data = dict(latest)

    data["temperature_ok"] = MIN_TEMP <= data["temperature"] <= MAX_TEMP
    data["cooling"] = data["temperature"] > MAX_TEMP
    data["open_flap"] = data["humidity"] > MAX_HUMIDITY

    return jsonify(data)


# RFID adgangslog
@app.get("/api/access-log")
@app.auth_required(auth, roles=[
    "ejer",
    "sygeplejerske",
    "afloeser",
    "projektgruppe"
])
def api_access_log():
    return jsonify(ACCESS_LOG)

# Journal
@app.get("/api/journal")
@app.auth_required(auth, roles=[
    "ejer",
    "sygeplejerske",
    "afloeser",
    "projektgruppe"
])
def api_journal():
    return jsonify(JOURNAL)
    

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


# Start programmet
if __name__ == "__main__":
    logging.info("W.A.N.D.A. starter")

    threading.Thread(
        target=sensor_loop,
        daemon=True
    ).start()

    app.run(host="0.0.0.0", port=5000)
