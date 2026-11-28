-- W.A.N.D.A. databaseskema (struktur uden data)
-- Opret databasen først:  sudo -u postgres createdb wanda_db
-- Kør derefter:           sudo -u postgres psql -d wanda_db < db/schema.sql
-- Scriptet kan køres flere gange uden at slette noget (IF NOT EXISTS).


-- ---------- Brugere og roller ----------

CREATE TABLE IF NOT EXISTS roller (
    rolle_id    SERIAL PRIMARY KEY,
    rolle_navn  VARCHAR(50) NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS brugere (
    bruger_id         SERIAL PRIMARY KEY,
    navn              TEXT NOT NULL,
    brugernavn        TEXT UNIQUE,
    adgangskode_hash  TEXT,                       -- hash fra Werkzeug, aldrig klartekst
    oprettet_dato     TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS brugerroller (
    bruger_id  INTEGER NOT NULL REFERENCES brugere(bruger_id),
    rolle_id   INTEGER NOT NULL REFERENCES roller(rolle_id),
    PRIMARY KEY (bruger_id, rolle_id)
);


-- ---------- Borgere og journal ----------

CREATE TABLE IF NOT EXISTS borgere (
    borger_id  SERIAL PRIMARY KEY,
    navn          TEXT NOT NULL,
    noter         TEXT,
    foedselsdato  DATE,                           -- bruges til at vise alder
    boks_nr       INTEGER                         -- borgerens boks i skabet
);

CREATE TABLE IF NOT EXISTS journal (
    journal_id     SERIAL PRIMARY KEY,
    borger_id      INTEGER REFERENCES borgere(borger_id),
    bruger_id      INTEGER REFERENCES brugere(bruger_id),
    journalnotat   TEXT NOT NULL,
    oprettet_dato  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);


-- ---------- RFID og adgangslog ----------

CREATE TABLE IF NOT EXISTS rfid_kort (
    kort_id       SERIAL PRIMARY KEY,
    bruger_id     INTEGER REFERENCES brugere(bruger_id),
    kort_unikid   TEXT NOT NULL UNIQUE,           -- chippens nummer
    aktiv         BOOLEAN DEFAULT TRUE
);

CREATE TABLE IF NOT EXISTS adgangslog (
    log_id            SERIAL PRIMARY KEY,
    bruger_id         INTEGER REFERENCES brugere(bruger_id),  -- tom ved ukendt chip
    kort_id           TEXT,                                   -- det scannede chipnummer
    adgang_godkendt   BOOLEAN NOT NULL,
    adgangstidspunkt  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);


-- ---------- Sensordata (fra ESP32 via MQTT) ----------

CREATE TABLE IF NOT EXISTS sensordata (
    data_id         SERIAL PRIMARY KEY,
    temperatur      NUMERIC(5,2),
    luftfugtighed   NUMERIC(5,2),
    maaletidspunkt  TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    reed            INTEGER    -- dørmaget: 1 = lukket, 0 = åben
);


-- ---------- Aktuatorer (kommandoer fra Pi til ESP03) ----------

CREATE TABLE IF NOT EXISTS aktuator_log (
    log_id     SERIAL PRIMARY KEY,
    tidspunkt  TIMESTAMP DEFAULT NOW(),
    aktuator   VARCHAR(20),                       -- solenoid, cooler eller servo
    vaerdi     VARCHAR(10),                       -- ON eller OFF
    bruger_id  INTEGER                            -- hvem der udløste den (tom ved automatik)
);
