
-- 1. BRUGERE
-- Gemmer alle personer i systemet

CREATE TABLE brugere (
    bruger_id SERIAL PRIMARY KEY,
    navn VARCHAR(100) NOT NULL,
    brugernavn VARCHAR(50) UNIQUE,
    adgangskode_hash VARCHAR(255),
    oprettet_dato TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);


-- 2. ROLLER
-- Bestemmer brugerens adgang til systemet

CREATE TABLE roller (
    rolle_id SERIAL PRIMARY KEY,
    rolle_navn VARCHAR(50) NOT NULL UNIQUE
);


INSERT INTO roller (rolle_navn)
VALUES
('ejer'),
('sygeplejerske'),
('afloeser'),
('udvikler')
ON CONFLICT (rolle_navn) DO NOTHING;

-- så den samme rolle ikke bliver oprettet flere gange


-- 3. BRUGERROLLER
-- Forbinder brugere med deres roller

CREATE TABLE brugerroller (
    bruger_id INTEGER REFERENCES brugere(bruger_id),
    rolle_id INTEGER REFERENCES roller(rolle_id),
    PRIMARY KEY (bruger_id, rolle_id)
);


-- 4. BORGERE
-- Gemmer oplysninger om borgerne

CREATE TABLE borgere (
    borger_id SERIAL PRIMARY KEY,
    navn VARCHAR(100) NOT NULL,
    noter TEXT
);


-- 5. MEDICINSKABE
-- Gemmer oplysninger om medicinskabene

CREATE TABLE medicinskabe (
    skab_id SERIAL PRIMARY KEY,
    borger_id INTEGER REFERENCES borgere(borger_id),
    skab_navn VARCHAR(100) NOT NULL,
    min_temperatur DECIMAL(4,2) DEFAULT 2.00,
    maks_temperatur DECIMAL(4,2) DEFAULT 8.00
);


-- 6. RFID_KORT
-- Gemmer brugernes RFID-kort

CREATE TABLE rfid_kort (
    kort_id SERIAL PRIMARY KEY,
    bruger_id INTEGER REFERENCES brugere(bruger_id),
    kort_unikid VARCHAR(100) UNIQUE NOT NULL,
    aktiv BOOLEAN DEFAULT TRUE
);


-- 7. ADGANGSLOG
-- Registrerer hvem der forsøger at åbne skabet

CREATE TABLE adgangslog (
    log_id SERIAL PRIMARY KEY,
    skab_id INTEGER REFERENCES medicinskabe(skab_id),
    bruger_id INTEGER REFERENCES brugere(bruger_id),
    kort_id VARCHAR(100),
    adgang_godkendt BOOLEAN NOT NULL,
    adgangstidspunkt TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 8. SENSORDATA
-- Gemmer temperatur og luftfugtighed

CREATE TABLE sensordata (
    data_id SERIAL PRIMARY KEY,
    skab_id INTEGER REFERENCES medicinskabe(skab_id),
    temperatur DECIMAL(5,2),
    luftfugtighed DECIMAL(5,2),
    maaletidspunkt TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);


-- 9. JOURNAL
-- Gemmer journalnotater om borgerne

CREATE TABLE journal (
    journal_id SERIAL PRIMARY KEY,
    borger_id INTEGER REFERENCES borgere(borger_id),
    bruger_id INTEGER REFERENCES brugere(bruger_id),
    journalnotat TEXT NOT NULL,
    oprettet_dato TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);



