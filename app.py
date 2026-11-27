"""W.A.N.D.A. - web server and API for the smart medicine cabinet.

This file contains:
- helper functions that read and write data in PostgreSQL
- the website pages (login, overview, journal, database overview)
- the API under /api/, which requires a token and a role

The MQTT receiver is in mqtt_modtager.py and is started at the bottom of this file.
"""

import logging
import threading
from datetime import date

from apiflask import APIFlask
from flask import jsonify, redirect, render_template, request

from mqtt_modtager import send_command, start_mqtt_thread
from auth.login import check_login
from auth.tokens import TOKEN_LIFETIME_SECONDS, auth, create_token, read_token
from auth.users import get_user
from database.db import get_connection
from auth.permissions import ADMIN_ROLES, DATA_ROLES

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
# Skjul linjerne om hver side-forespørgsel (GET /dashboard osv.)
logging.getLogger("werkzeug").setLevel(logging.WARNING)
app = APIFlask(__name__)

# Grænser for medicinskabet
MIN_TEMP = 2
MAX_TEMP = 8
MAX_HUMIDITY = 45

# Value from the reed switch (door contact) when the cabinet is closed
REED_CLOSED_VALUE = 1


def get_access_log():
    """Get the 05 latest RFID scans from the table adgangslog.

    Returns a list with time, name and whether access was granted.
    Unknown chips (without a user) are shown as "Ukendt chip".
    """
    query = """
        SELECT a.adgangstidspunkt, b.navn, a.adgang_godkendt
        FROM adgangslog a
        LEFT JOIN brugere b ON a.bruger_id = b.bruger_id
        ORDER BY a.adgangstidspunkt DESC
        LIMIT 5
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


def get_last_access():
    """Get the latest granted access, who opened the cabinet last.

    Returns a dictionary with time and name, or None if nobody has opened it yet.
    """
    query = """
        SELECT a.adgangstidspunkt, b.navn
        FROM adgangslog a
        JOIN brugere b ON a.bruger_id = b.bruger_id
        WHERE a.adgang_godkendt = true
        ORDER BY a.adgangstidspunkt DESC
        LIMIT 5
    """

    with get_connection() as conn:
        row = conn.execute(query).fetchone()

    if row is None:
        return None

    tidspunkt, navn = row
    return {"time": tidspunkt.strftime("%Y-%m-%d %H:%M"), "name": navn}


def get_patient():
    """Get the patient (Jens) with age, box number and notes.

    The age is calculated from foedselsdato. Returns a dict with name,
    birth_date, age, box and notes, or None if there is no patient in
    the database.
    """
    with get_connection() as conn:
        row = conn.execute(
            "SELECT navn, foedselsdato, boks_nr, noter FROM borgere "
            "ORDER BY borger_id LIMIT 1"
        ).fetchone()

    if row is None:
        return None

    name, birth_date, box, notes = row
    age = None
    birth_text = None
    if birth_date is not None:
        today = date.today()
        # Subtract 1 if the birthday has not happened yet this year
        before_birthday = (today.month, today.day) < (birth_date.month, birth_date.day)
        age = today.year - birth_date.year - before_birthday
        birth_text = birth_date.strftime("%d-%m-%Y")

    return {
        "name": name,
        "birth_date": birth_text,
        "age": age,
        "box": box,
        "notes": notes,
    }


def register_rfid_scan(kort_unikid):
    """Save an RFID scan in adgangslog and open the cabinet if allowed.

    Called from mqtt_modtager.py when the ESP32 sends a chip number.
    Access is only granted if the card exists in rfid_kort (database), is active
    and belongs to a user (sygeplejerske, ejer). If granted, the solenoid is switched on for
    5 seconds.

    Returns True if access is granted, otherwise False.
    """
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

    # Godkendt kort: åbn skabet i 5 sekunder (kommando til ESP03 -> ESP04)
    if godkendt:
        send_command(solenoid="ON", user_id=bruger_id)
        threading.Timer(
            10, send_command, kwargs={"solenoid": "OFF", "user_id": bruger_id}
        ).start()

    return godkendt


def get_latest_sensor():
    """Get the latest data from the table "sensordata".

    Rows without temperature and humidity, ex. pure RFID data, are skipped.
    Returns temperature, humidity, time and door_closed (True/False from the
    reed switch, None if unknown), or None if there are no measurements yet.
    """
    query = """
        SELECT temperatur, luftfugtighed, maaletidspunkt, reed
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

    temperatur, luftfugtighed, tidspunkt, reed = row
    return {
        "temperature": float(temperatur),
        "humidity": float(luftfugtighed),
        "time": tidspunkt.strftime("%H:%M:%S") if tidspunkt else "-",
        "door_closed": None if reed is None else reed == REED_CLOSED_VALUE,
    }


def get_journal(limit=10):
    """Get the latest journal notes from the table journal (10 by default).

    Returns a list with time, author and text. The newest note comes first.
    """
    query = """
        SELECT j.oprettet_dato, b.navn, j.journalnotat
        FROM journal j
        LEFT JOIN brugere b ON j.bruger_id = b.bruger_id
        ORDER BY j.oprettet_dato DESC
        LIMIT %s
    """

    with get_connection() as conn:
        rows = conn.execute(query, (limit,)).fetchall()

    return [
        {
            "time": tidspunkt.strftime("%Y-%m-%d %H:%M") if tidspunkt else "-",
            "author": navn,
            "text": notat,
        }
        for tidspunkt, navn, notat in rows
    ]


def add_journal_note(bruger_id, tekst):
    """Save a journal note for the patient.

    The note is saved together with the user who wrote it.
    Returns False if there is no patient in the database.
    """
    query = """
        INSERT INTO journal (borger_id, bruger_id, journalnotat)
        SELECT borger_id, %s, %s FROM borgere ORDER BY borger_id LIMIT 1
        RETURNING journal_id
    """

    with get_connection() as conn:
        row = conn.execute(query, (bruger_id, tekst)).fetchone()

    return row is not None


def get_sensor_status():
    """Collect sensor data and status for the dashboard and the API.

    Besides temperature, humidity and time, it calculates:
    - temperature_ok: the temperature is between MIN_TEMP and MAX_TEMP (2 and 8, called at the beginning of the file)
    - cooling: cooling should be on (the temperature is above 8)
    - open_flap: the vent flap should be open (the humidity is above 60%)
    - humidity_ok: the humidity is at most MAX_HUMIDITY (60%)
    - door_closed: the cabinet is closed (reed switch), None if unknown

    If there are no measurements yet, empty values are returned.
    """
    data = get_latest_sensor()

    if data is None:
        return {
            "temperature": None, "humidity": None, "time": "-",
            "temperature_ok": False, "cooling": False, "open_flap": False,
            "humidity_ok": False, "door_closed": None,
        }

    data["temperature_ok"] = MIN_TEMP <= data["temperature"] <= MAX_TEMP
    data["cooling"] = data["temperature"] > MAX_TEMP
    data["open_flap"] = data["humidity"] > MAX_HUMIDITY
    data["humidity_ok"] = data["humidity"] <= MAX_HUMIDITY

    return data



def note_error(tekst):
    """Check a journal note.

    Returns an error text if the note is empty or too long (over 1000
    characters), otherwise None.
    """
    if not tekst:
        return "Notatet er tomt"

    if len(tekst) > 1000:
        return "Notatet er for langt (max 1000 tegn)"

    return None


def get_logged_in_user():
    """Get the logged-in user from the login cookie.

    The website stores the login token in a cookie. Returns the user
    (with roles), or None if the user is not logged in or the token is
    invalid or expired.
    """
    token = request.cookies.get("token")

    if not token:
        return None

    user_id = read_token(token)

    if user_id is None:
        return None

    return get_user(user_id)


def has_role(user, roles):
    """Return True if the user has at least one of the roles in the list (roller in the database)."""
    return any(role in roles for role in user["roller"])


@app.context_processor
def add_user_to_templates():
    """Make the logged in user available in all templates as current_user.

    Used in the menu to show "Log ind" or "Log ud".
    """
    return {"current_user": get_logged_in_user()}




@app.get("/")
def index():
    """The front page."""
    return render_template("index.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    """Login.

    GET shows the login page.
    POST with JSON returns a token (for the API). POST with a form sets a
    cookie and redirects the user to the overview (for the website).
    Only roles in DATA_ROLES in permissions.py get access to the website.
    """

    if request.method == "GET":
        return render_template("login.html")

    # API: JSON ind, token ud
    if request.is_json:
        data = request.get_json(silent=True) or {}

        user = check_login(data.get("brugernavn", "").strip(), data.get("adgangskode", ""))

        if user is None:
            return jsonify(
                message="Forkert brugernavn eller adgangskode."
            ), 401

        return jsonify({
            "token": create_token(user["bruger_id"]),
            "token_type": "Bearer"
        })

    brugernavn = request.form.get("brugernavn", "").strip()
    adgangskode = request.form.get("adgangskode", "")

    user = check_login(brugernavn, adgangskode)

    if user is None:
        return render_template(
            "login.html", error="Forkert brugernavn eller adgangskode."
        ), 401

    if not has_role(user, DATA_ROLES):
        return render_template(
            "login.html", error="Din rolle har ikke adgang til hjemmesiden."
        ), 403

    response = redirect("/dashboard")
    response.set_cookie(
        "token",
        create_token(user["bruger_id"]),
        max_age=TOKEN_LIFETIME_SECONDS,
        httponly=True,
        samesite="Lax",
    )
    return response


@app.get("/logout")
def logout():
    """Log out by deleting the cookie and send the user to the front page."""
    response = redirect("/")
    response.delete_cookie("token")
    return response


@app.get("/dashboard")
def dashboard():
    """The overview: sensor data, last access, RFID log and journal.

    Requires login and a role in DATA_ROLES, otherwise the user is sent to login.
    """
    user = get_logged_in_user()

    if user is None or not has_role(user, DATA_ROLES):
        return redirect("/login")

    return render_template(
        "dashboard.html",
        user=user,
        sensor=get_sensor_status(),
        last=get_last_access(),
        patient=get_patient(),
        access_log=get_access_log(),
        journal=get_journal(),
        can_see_database=has_role(user, ADMIN_ROLES),
    )


@app.get("/journal")
def show_journal():
    """The patient's journal: personal information and all notes.

    Requires login and a role in DATA_ROLES, otherwise the user is sent to login.
    """
    user = get_logged_in_user()

    if user is None or not has_role(user, DATA_ROLES):
        return redirect("/login")

    return render_template(
        "journal.html",
        user=user,
        patient=get_patient(),
        journal=get_journal(limit=100),
    )


@app.route("/journal/ny", methods=["GET", "POST"])
def new_note():
    """Form for a new journal note.

    GET shows the form. POST saves the note and sends the user back to the
    overview. On an error the form is shown again with the error text.
    Requires login and a role in DATA_ROLES.
    """
    user = get_logged_in_user()

    if user is None or not has_role(user, DATA_ROLES):
        return redirect("/login")

    if request.method == "GET":
        return render_template("ny_note.html")

    tekst = request.form.get("text", "").strip()
    error = note_error(tekst)

    if error is None and not add_journal_note(user["bruger_id"], tekst):
        error = "Der er ingen borger i databasen"

    if error:
        return render_template("ny_note.html", error=error, text=tekst), 400

    logging.info("Journalnotat gemt af %s", user["brugernavn"])
    return redirect("/dashboard")


@app.get("/database")
def database():
    """Database overview (page). Only for the roles in ADMIN_ROLES (the project group).

    Other roles are sent back to the overview, and users who are not
    logged in are sent to login.
    """
    user = get_logged_in_user()

    if user is None:
        return redirect("/login")

    if not has_role(user, ADMIN_ROLES):
        return redirect("/dashboard")

    return render_template("database.html", tables=get_table_structure())


def get_table_structure():
    """Get tables and columns from the database for the database overview.

    Returns a list with one dict per table, with the column names, data
    types and any foreign keys. Only shows the structure, not the data itself.
    """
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

    return list(tables.values())


# ---------- API (kræver token og rolle) ----------

@app.get("/api/me")
@app.auth_required(auth, roles=DATA_ROLES)
def api_me():
    """Information about the logged-in user: name, username and roles."""
    user = auth.current_user

    return jsonify(
        navn=user["navn"],
        brugernavn=user["brugernavn"],
        roller=user["roller"]
    )


@app.get("/api/sensor/latest")
@app.auth_required(auth, roles=DATA_ROLES)
def api_sensor():
    """Latest temperature and humidity, plus status for cooling and vent flap."""
    return jsonify(get_sensor_status())


@app.get("/api/access-log")
@app.auth_required(auth, roles=DATA_ROLES)
def api_access_log():
    """RFID access log: the 10 latest scans."""
    return jsonify(get_access_log())


@app.get("/api/access-log/last")
@app.auth_required(auth, roles=DATA_ROLES)
def api_last_access():
    """Who opened the cabinet last. Empty response if nobody has opened it yet."""
    return jsonify(get_last_access() or {})


@app.get("/api/journal")
@app.auth_required(auth, roles=DATA_ROLES)
def api_journal():
    """Journal notes: the 10 latest."""
    return jsonify(get_journal())


@app.post("/api/journal")
@app.auth_required(auth, roles=DATA_ROLES)
def api_add_journal():
    """Save a new journal note.

    Expects JSON with the field "text". Responds 201 on success and 400 if
    the note is empty, too long, or there is no patient.
    """
    data = request.get_json(silent=True) or {}
    tekst = str(data.get("text", "")).strip()

    error = note_error(tekst)

    if error:
        return jsonify(error=error), 400

    user = auth.current_user

    if not add_journal_note(user["bruger_id"], tekst):
        return jsonify(error="Der er ingen borger i databasen"), 400

    logging.info("Journalnotat gemt af %s", user["brugernavn"])
    return jsonify(ok=True), 201


@app.get("/api/database")
@app.auth_required(auth, roles=ADMIN_ROLES)
def api_database():
    """Database overview (API): tables and columns. Only for the project group."""
    return jsonify(get_table_structure())


if __name__ == "__main__":
    logging.info("W.A.N.D.A. starter")

  
    start_mqtt_thread(register_rfid_scan)

    app.run(host="0.0.0.0", port=5000)