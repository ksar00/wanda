
import logging
import random
import threading
import time
from datetime import datetime

from apiflask import APIFlask
from flask import jsonify, redirect, render_template, request

from auth.login import check_login
from auth.tokens import auth, create_token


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


# Grænseværdier
MIN_TEMP = 2
MAX_TEMP = 8
MAX_HUMIDITY = 60


# Demodata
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
        message="Logget ud. Klienten skal slette sit token."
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


# Test af ejer-adgang
@app.get("/api/admin-test")
@app.auth_required(auth, roles=["ejer"])
def admin_test():
    user = auth.current_user

    return jsonify(
        message="Adgang godkendt",
        bruger=user["brugernavn"],
        roller=user["roller"]
    )


# Start programmet
if __name__ == "__main__":
    logging.info("W.A.N.D.A. starter")

    threading.Thread(
        target=sensor_loop,
        daemon=True
    ).start()

    app.run(host="0.0.0.0", port=5000)
