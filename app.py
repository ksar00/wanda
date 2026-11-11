import logging
import random
import threading
import time
from datetime import datetime

import bcrypt
from flask import Flask, jsonify, redirect, render_template, request, session

app = Flask(__name__)
app.secret_key = "kun-til-udvikling"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.FileHandler("wanda.log"), logging.StreamHandler()],
)

# Grænseværdier
MIN_TEMP = 2
MAX_TEMP = 8
MAX_HUMIDITY = 60

# Demobrugere (senere kommer de fra PostgreSQL)
USERS = {
    "ejer": {"hash": bcrypt.hashpw(b"Demo#Ejer2026!", bcrypt.gensalt()), "role": "owner"},
    "sygeplejerske": {"hash": bcrypt.hashpw(b"Demo#Pleje2026!", bcrypt.gensalt()), "role": "nurse"},
    "afloeser": {"hash": bcrypt.hashpw(b"Demo#Afloeser2026!", bcrypt.gensalt()), "role": "substitute"},
}

# Demodata
ACCESS_LOG = [
    {"time": "2026-11-10 15:03", "name": "Ukendt chip", "granted": False},
    {"time": "2026-11-10 12:40", "name": "Afløser (chip 2)", "granted": True},
    {"time": "2026-11-10 08:12", "name": "Sygeplejerske (chip 1)", "granted": True},
]
JOURNAL = [
    {"time": "2026-11-10 08:15", "author": "Sygeplejerske", "text": "Medicinboks tjekket, temperatur OK."},
    {"time": "2026-11-09 09:00", "author": "Sygeplejerske", "text": "Insulin udleveret, borger har det godt."},
]

# Falsk sensor, der kører i sin egen tråd
latest = {"temperature": 5, "humidity": 45, "time": "-"}
lock = threading.Lock()


def sensor_loop():
    while True:
        with lock:
            latest["temperature"] = round(random.uniform(3, 9), 1)
            latest["humidity"] = round(random.uniform(40, 70), 1)
            latest["time"] = datetime.now().strftime("%H:%M:%S")
        time.sleep(3)


def allowed():
    return session.get("role") in ("owner", "nurse")



@app.route("/")
def index():
    return render_template("index.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    error = None
    if request.method == "POST":
        username = request.form.get("username", "").strip().lower()
        password = request.form.get("password", "")
        user = USERS.get(username)

        if user is None or not bcrypt.checkpw(password.encode(), user["hash"]):
            error = "Forkert brugernavn eller password"
            logging.warning("Login mislykket: %r", username)
        elif user["role"] == "substitute":
            error = "Afløsere har kun adgang via RFID"
            logging.warning("Afløser forsøgte at logge ind: %r", username)
        else:
            session["user"] = username
            session["role"] = user["role"]
            logging.info("Login OK: %s", username)
            return redirect("/dashboard")

    return render_template("login.html", error=error)


@app.route("/logout")
def logout():
    logging.info("Logget ud: %s", session.get("user"))
    session.clear()
    return redirect("/")


@app.route("/dashboard")
def dashboard():
    if not allowed():
        return redirect("/login")
    return render_template("dashboard.html", user=session["user"],
                           access_log=ACCESS_LOG, journal=JOURNAL)



@app.route("/api/sensor/latest")
def api_sensor():
    if not allowed():
        return jsonify(error="Ingen adgang"), 403
    with lock:
        data = dict(latest)
    data["temperature_ok"] = MIN_TEMP <= data["temperature"] <= MAX_TEMP
    data["cooling"] = data["temperature"] > MAX_TEMP
    data["open_flap"] = data["humidity"] > MAX_HUMIDITY
    return jsonify(data)


@app.route("/api/access-log")
def api_access_log():
    if not allowed():
        return jsonify(error="Ingen adgang"), 403
    return jsonify(ACCESS_LOG)


@app.route("/api/journal")
def api_journal():
    if not allowed():
        return jsonify(error="Ingen adgang"), 403
    return jsonify(JOURNAL)


if __name__ == "__main__":
    logging.info("W.A.N.D.A. starter")
    threading.Thread(target=sensor_loop, daemon=True).start()
    app.run(host="0.0.0.0", port=5000)