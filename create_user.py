

import getpass
import re

import psycopg
from werkzeug.security import generate_password_hash

from database.db import get_connection
from password_rules import RULES_TEXT, is_strong_password

# Brugernavn: 3-20 tegn, kun små bogstaver, tal, punktum og understreg
USERNAME_PATTERN = re.compile(r"^[a-z0-9._]{3,20}$")

# Afløsere bruger kun RFID og har ikke login til hjemmesiden
WEBSITE_ROLES = ("ejer", "sygeplejerske", "projektgruppe")


def create_user(name, username, role, password):
    """Save a new user with a hashed password and one role.

    Returns the new bruger_id, or None if the username already exists.
    """
    password_hash = generate_password_hash(password)

    try:
        with get_connection() as conn:
            role_row = conn.execute(
                "SELECT rolle_id FROM roller WHERE rolle_navn = %s", (role,)
            ).fetchone()
            if role_row is None:
                raise ValueError(f"Rollen '{role}' findes ikke i tabellen roller")

            user_id = conn.execute(
                "INSERT INTO brugere (navn, brugernavn, adgangskode_hash) "
                "VALUES (%s, %s, %s) RETURNING bruger_id",
                (name, username, password_hash),
            ).fetchone()[0]

            conn.execute(
                "INSERT INTO brugerroller (bruger_id, rolle_id) VALUES (%s, %s)",
                (user_id, role_row[0]),
            )
    except psycopg.errors.UniqueViolation:
        return None

    return user_id


def main():
    """Ask for the user's details and create the user."""
    name = input("Navn: ").strip()
    username = input("Brugernavn: ").strip().lower()
    if not name or not username:
        print("Navn og brugernavn må ikke være tomme.")
        return
    if not USERNAME_PATTERN.match(username):
        print("Brugernavnet skal være 3-20 tegn: små bogstaver, tal, punktum eller understreg.")
        return

    role = input(f"Rolle ({'/'.join(WEBSITE_ROLES)}): ").strip().lower()
    if role not in WEBSITE_ROLES:
        print("Ugyldig rolle. Afløsere bruger kun RFID og skal ikke oprettes her.")
        return

    password = getpass.getpass("Adgangskode: ")
    if not is_strong_password(password):
        print("Adgangskoden er for svag. " + RULES_TEXT)
        return
    if password != getpass.getpass("Gentag adgangskode: "):
        print("De to adgangskoder er ikke ens.")
        return

    user_id = create_user(name, username, role, password)
    if user_id is None:
        print("Brugernavnet findes allerede.")
        return

    print(f"Bruger '{username}' oprettet som {role} (bruger_id {user_id}).")


if __name__ == "__main__":
    main()
