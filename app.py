import logging

from apiflask import APIFlask
from flask import jsonify, redirect, render_template, request

from mqtt_modtager import start_mqtt_thread
from auth.login import check_login
from auth.tokens import TOKEN_LIFETIME_SECONDS, auth, create_token, read_token
from auth.users import get_user
from database.db import get_connection
from auth.permissions import ADMIN_ROLES, DATA_ROLES

app = APIFlask(__name__)

# Grænser for medicinskabet
MIN_TEMP = 2
MAX_TEMP = 8
MAX_HUMIDITY = 60



#Henter de seneste RFID-registreringer fra tabellen "adgangslog"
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


#Henter den seneste godkendte adgang (hvem der sidst kom ind i medicinskabet)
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


#Gemmer en RFID-scanning i adgangslog og returnerer True, hvis adgangen er godkendt.
#Kaldes fra mqtt_modtager.py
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


#Henter den seneste måling fra tabellen sensordata
#rækker uden temperatur og luftfugtighed, fx ren RFID-data, springes over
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


#Henter de seneste journalnotater fra tabellen journal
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


def add_journal_note(bruger_id, tekst):
    """Gemmer et notat i journalen for den (eneste) borger. Returnerer False, hvis der ingen borger er."""
    query = """
        INSERT INTO journal (borger_id, bruger_id, journalnotat)
        SELECT borger_id, %s, %s FROM borgere ORDER BY borger_id LIMIT 1
        RETURNING journal_id
    """

    with get_connection() as conn:
        row = conn.execute(query, (bruger_id, tekst)).fetchone()

    return row is not None


#Samler sensorværdier og status til dashboardet og API'et
def get_sensor_status():
    data = get_latest_sensor()

   
    if data is None:
        return {
            "temperature": None, "humidity": None, "time": "-",
            "temperature_ok": False, "cooling": False, "open_flap": False,
        }

    data["temperature_ok"] = MIN_TEMP <= data["temperature"] <= MAX_TEMP
    data["cooling"] = data["temperature"] > MAX_TEMP
    data["open_flap"] = data["humidity"] > MAX_HUMIDITY

    return data


# Tjekker et journalnotat. Returnerer en fejltekst, eller None hvis notatet er i orden.
def note_error(tekst):
    if not tekst:
        return "Notatet er tomt"

    if len(tekst) > 1000:
        return "Notatet er for langt (max 1000 tegn)"

    return None


#Hjemmesiden gemmer login-tokenet i en cookie
#Returnerer brugeren, eller None hvis man ikke er logget ind.
def get_logged_in_user():
    token = request.cookies.get("token")

    if not token:
        return None

    user_id = read_token(token)

    if user_id is None:
        return None

    return get_user(user_id)


# True, hvis brugeren har mindst én af rollerne
def has_role(user, roles):
    return any(role in roles for role in user["roller"])


# Gør den indloggede bruger tilgængelig i alle skabeloner (bruges i menuen)
@app.context_processor
def add_user_to_templates():
    return {"current_user": get_logged_in_user()}


# ---------- Sider og login ----------
# Forside
@app.get("/")
def index():
    return render_template("index.html")


# Login: JSON giver et token (API), en formular giver en cookie (hjemmesiden)
@app.route("/login", methods=["GET", "POST"])
def login():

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

    # Hjemmesiden: formular ind, cookie ud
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


# Logout: sletter cookien
@app.get("/logout")
def logout():
    response = redirect("/")
    response.delete_cookie("token")
    return response


# Overblik
@app.get("/dashboard")
def dashboard():
    user = get_logged_in_user()

    if user is None or not has_role(user, DATA_ROLES):
        return redirect("/login")

    return render_template(
        "dashboard.html",
        user=user,
        sensor=get_sensor_status(),
        last=get_last_access(),
        access_log=get_access_log(),
        journal=get_journal(),
        can_see_database=has_role(user, ADMIN_ROLES),
    )


# Nyt journalnotat (formular)
@app.route("/journal/ny", methods=["GET", "POST"])
def new_note():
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


# ---------- API (kræver login og rolle) ----------
# Brugeroplysninger
@app.get("/api/me")
@app.auth_required(auth, roles=DATA_ROLES)
def api_me():
    user = auth.current_user

    return jsonify(
        navn=user["navn"],
        brugernavn=user["brugernavn"],
        roller=user["roller"]
    )


# Seneste sensordata
@app.get("/api/sensor/latest")
@app.auth_required(auth, roles=DATA_ROLES)
def api_sensor():
    return jsonify(get_sensor_status())


# RFID adgangslog
@app.get("/api/access-log")
@app.auth_required(auth, roles=DATA_ROLES)
def api_access_log():
    return jsonify(get_access_log())


# Hvem åbnede medicinskabet sidst
@app.get("/api/access-log/last")
@app.auth_required(auth, roles=DATA_ROLES)
def api_last_access():
    return jsonify(get_last_access() or {})

# Journal
@app.get("/api/journal")
@app.auth_required(auth, roles=DATA_ROLES)
def api_journal():
    return jsonify(get_journal())


# Nyt journalnotat
@app.post("/api/journal")
@app.auth_required(auth, roles=DATA_ROLES)
def api_add_journal():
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


# Databaseoversigt (side) - kun projektgruppe
@app.get("/database")
def database():
    user = get_logged_in_user()

    if user is None:
        return redirect("/login")

    if not has_role(user, ADMIN_ROLES):
        return redirect("/dashboard")

    return render_template("database.html", tables=get_table_structure())

# Henter tabeller og kolonner til databaseoversigten
def get_table_structure():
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


# Databaseoversigt api
@app.get("/api/database")
@app.auth_required(auth, roles=ADMIN_ROLES)
def api_database():
    return jsonify(get_table_structure())


if __name__ == "__main__":
    logging.info("W.A.N.D.A. starter")


    # MQTT
    start_mqtt_thread(register_rfid_scan)

    app.run(host="0.0.0.0", port=5000)