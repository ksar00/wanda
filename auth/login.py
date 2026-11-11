from werkzeug.security import generate_password_hash
from auth.users import get_user_by_username


def create_user(navn: str, brugernavn: str, adgangskode: str) -> int:
    """Opretter en bruger med et hashet password."""

    if not navn.strip() or not brugernavn.strip() or not adgangskode:
        raise ValueError("Alle felter skal udfyldes.")

    password_hash = generate_password_hash(adgangskode)

    from database.db import get_connection

    query = """
        INSERT INTO brugere (navn, brugernavn, adgangskode_hash)
        VALUES (%s, %s, %s)
        RETURNING bruger_id
    """

    with get_connection() as conn:
        result = conn.execute(
            query,
            (navn, brugernavn, password_hash)
        ).fetchone()

        return result[0]


def check_login(brugernavn: str, adgangskode: str) -> dict | None:
    """Returnerer brugeren, hvis loginoplysningerne er korrekte."""

    from werkzeug.security import check_password_hash

    user = get_user_by_username(brugernavn)

    if user is None:
        return None

    if not check_password_hash(user["adgangskode_hash"], adgangskode):
        return None

    return user