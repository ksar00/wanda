--
-- PostgreSQL database dump
--

\restrict pyuJTs4OQDhrw4MiELeso3wV78aCYxNslsWAGY9VeWYEyQII6mVdwwK4ZYIGUuG

-- Dumped from database version 18.6 (Ubuntu 18.6-3build2)
-- Dumped by pg_dump version 18.6 (Ubuntu 18.6-3build2)

SET statement_timeout = 0;
SET lock_timeout = 0;
SET idle_in_transaction_session_timeout = 0;
SET transaction_timeout = 0;
SET client_encoding = 'UTF8';
SET standard_conforming_strings = on;
SELECT pg_catalog.set_config('search_path', '', false);
SET check_function_bodies = false;
SET xmloption = content;
SET client_min_messages = warning;
SET row_security = off;

SET default_tablespace = '';

SET default_table_access_method = heap;

--
-- Name: adgangslog; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.adgangslog (
    log_id integer NOT NULL,
    skab_id integer,
    bruger_id integer,
    kort_id text,
    adgang_godkendt boolean NOT NULL,
    adgangstidspunkt timestamp without time zone DEFAULT CURRENT_TIMESTAMP
);


--
-- Name: adgangslog_log_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.adgangslog_log_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: adgangslog_log_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.adgangslog_log_id_seq OWNED BY public.adgangslog.log_id;


--
-- Name: borgere; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.borgere (
    borger_id integer NOT NULL,
    navn text NOT NULL,
    noter text
);


--
-- Name: borgere_borger_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.borgere_borger_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: borgere_borger_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.borgere_borger_id_seq OWNED BY public.borgere.borger_id;


--
-- Name: brugere; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.brugere (
    bruger_id integer NOT NULL,
    navn text NOT NULL,
    brugernavn text,
    adgangskode_hash text,
    oprettet_dato timestamp without time zone DEFAULT CURRENT_TIMESTAMP
);


--
-- Name: brugere_bruger_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.brugere_bruger_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: brugere_bruger_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.brugere_bruger_id_seq OWNED BY public.brugere.bruger_id;


--
-- Name: brugerroller; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.brugerroller (
    bruger_id integer NOT NULL,
    rolle_id integer NOT NULL
);


--
-- Name: journal; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.journal (
    journal_id integer NOT NULL,
    borger_id integer,
    bruger_id integer,
    journalnotat text NOT NULL,
    oprettet_dato timestamp without time zone DEFAULT CURRENT_TIMESTAMP
);


--
-- Name: journal_journal_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.journal_journal_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: journal_journal_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.journal_journal_id_seq OWNED BY public.journal.journal_id;


--
-- Name: medicinskabe; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.medicinskabe (
    skab_id integer NOT NULL,
    borger_id integer,
    skab_navn text NOT NULL,
    min_temperatur numeric(4,2) DEFAULT 2.00,
    maks_temperatur numeric(4,2) DEFAULT 8.00
);


--
-- Name: medicinskabe_skab_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.medicinskabe_skab_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: medicinskabe_skab_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.medicinskabe_skab_id_seq OWNED BY public.medicinskabe.skab_id;


--
-- Name: rfid_kort; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.rfid_kort (
    kort_id integer NOT NULL,
    bruger_id integer,
    kort_unikid text NOT NULL,
    aktiv boolean DEFAULT true
);


--
-- Name: rfid_kort_kort_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.rfid_kort_kort_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: rfid_kort_kort_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.rfid_kort_kort_id_seq OWNED BY public.rfid_kort.kort_id;


--
-- Name: roller; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.roller (
    rolle_id integer NOT NULL,
    rolle_navn character varying(50) NOT NULL
);


--
-- Name: roller_rolle_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.roller_rolle_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: roller_rolle_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.roller_rolle_id_seq OWNED BY public.roller.rolle_id;


--
-- Name: sensordata; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.sensordata (
    data_id integer NOT NULL,
    skab_id integer,
    temperatur numeric(5,2),
    luftfugtighed numeric(5,2),
    maaletidspunkt timestamp without time zone DEFAULT CURRENT_TIMESTAMP,
    reed integer,
    rfid_uid character varying(50)
);


--
-- Name: sensordata_data_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.sensordata_data_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: sensordata_data_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.sensordata_data_id_seq OWNED BY public.sensordata.data_id;


--
-- Name: adgangslog log_id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.adgangslog ALTER COLUMN log_id SET DEFAULT nextval('public.adgangslog_log_id_seq'::regclass);


--
-- Name: borgere borger_id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.borgere ALTER COLUMN borger_id SET DEFAULT nextval('public.borgere_borger_id_seq'::regclass);


--
-- Name: brugere bruger_id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.brugere ALTER COLUMN bruger_id SET DEFAULT nextval('public.brugere_bruger_id_seq'::regclass);


--
-- Name: journal journal_id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.journal ALTER COLUMN journal_id SET DEFAULT nextval('public.journal_journal_id_seq'::regclass);


--
-- Name: medicinskabe skab_id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.medicinskabe ALTER COLUMN skab_id SET DEFAULT nextval('public.medicinskabe_skab_id_seq'::regclass);


--
-- Name: rfid_kort kort_id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.rfid_kort ALTER COLUMN kort_id SET DEFAULT nextval('public.rfid_kort_kort_id_seq'::regclass);


--
-- Name: roller rolle_id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.roller ALTER COLUMN rolle_id SET DEFAULT nextval('public.roller_rolle_id_seq'::regclass);


--
-- Name: sensordata data_id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.sensordata ALTER COLUMN data_id SET DEFAULT nextval('public.sensordata_data_id_seq'::regclass);


--
-- Name: adgangslog adgangslog_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.adgangslog
    ADD CONSTRAINT adgangslog_pkey PRIMARY KEY (log_id);


--
-- Name: borgere borgere_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.borgere
    ADD CONSTRAINT borgere_pkey PRIMARY KEY (borger_id);


--
-- Name: brugere brugere_brugernavn_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.brugere
    ADD CONSTRAINT brugere_brugernavn_key UNIQUE (brugernavn);


--
-- Name: brugere brugere_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.brugere
    ADD CONSTRAINT brugere_pkey PRIMARY KEY (bruger_id);


--
-- Name: brugerroller brugerroller_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.brugerroller
    ADD CONSTRAINT brugerroller_pkey PRIMARY KEY (bruger_id, rolle_id);


--
-- Name: journal journal_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.journal
    ADD CONSTRAINT journal_pkey PRIMARY KEY (journal_id);


--
-- Name: medicinskabe medicinskabe_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.medicinskabe
    ADD CONSTRAINT medicinskabe_pkey PRIMARY KEY (skab_id);


--
-- Name: rfid_kort rfid_kort_kort_unikid_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.rfid_kort
    ADD CONSTRAINT rfid_kort_kort_unikid_key UNIQUE (kort_unikid);


--
-- Name: rfid_kort rfid_kort_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.rfid_kort
    ADD CONSTRAINT rfid_kort_pkey PRIMARY KEY (kort_id);


--
-- Name: roller roller_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.roller
    ADD CONSTRAINT roller_pkey PRIMARY KEY (rolle_id);


--
-- Name: roller roller_rolle_navn_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.roller
    ADD CONSTRAINT roller_rolle_navn_key UNIQUE (rolle_navn);


--
-- Name: sensordata sensordata_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.sensordata
    ADD CONSTRAINT sensordata_pkey PRIMARY KEY (data_id);


--
-- Name: adgangslog adgangslog_bruger_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.adgangslog
    ADD CONSTRAINT adgangslog_bruger_id_fkey FOREIGN KEY (bruger_id) REFERENCES public.brugere(bruger_id);


--
-- Name: adgangslog adgangslog_skab_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.adgangslog
    ADD CONSTRAINT adgangslog_skab_id_fkey FOREIGN KEY (skab_id) REFERENCES public.medicinskabe(skab_id);


--
-- Name: brugerroller brugerroller_bruger_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.brugerroller
    ADD CONSTRAINT brugerroller_bruger_id_fkey FOREIGN KEY (bruger_id) REFERENCES public.brugere(bruger_id);


--
-- Name: brugerroller brugerroller_rolle_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.brugerroller
    ADD CONSTRAINT brugerroller_rolle_id_fkey FOREIGN KEY (rolle_id) REFERENCES public.roller(rolle_id);


--
-- Name: journal journal_borger_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.journal
    ADD CONSTRAINT journal_borger_id_fkey FOREIGN KEY (borger_id) REFERENCES public.borgere(borger_id);


--
-- Name: journal journal_bruger_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.journal
    ADD CONSTRAINT journal_bruger_id_fkey FOREIGN KEY (bruger_id) REFERENCES public.brugere(bruger_id);


--
-- Name: medicinskabe medicinskabe_borger_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.medicinskabe
    ADD CONSTRAINT medicinskabe_borger_id_fkey FOREIGN KEY (borger_id) REFERENCES public.borgere(borger_id);


--
-- Name: rfid_kort rfid_kort_bruger_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.rfid_kort
    ADD CONSTRAINT rfid_kort_bruger_id_fkey FOREIGN KEY (bruger_id) REFERENCES public.brugere(bruger_id);


--
-- Name: sensordata sensordata_skab_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.sensordata
    ADD CONSTRAINT sensordata_skab_id_fkey FOREIGN KEY (skab_id) REFERENCES public.medicinskabe(skab_id);


--
-- PostgreSQL database dump complete
--

\unrestrict pyuJTs4OQDhrw4MiELeso3wV78aCYxNslsWAGY9VeWYEyQII6mVdwwK4ZYIGUuG

