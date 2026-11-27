from database.db import get_connection


def get_user_by_username(brugernavn: str) -> dict | None:
    """Get a user and their roles from the database by username.

    Returns a dict with bruger_id, navn, brugernavn, adgangskode_hash and
    roller (a list of role names), or None if the username does not exist.
    Used at login.
    """
    query = """
        SELECT
            b.bruger_id,
            b.navn,
            b.brugernavn,
            b.adgangskode_hash,
            COALESCE(
                array_agg(r.rolle_navn)
                FILTER (WHERE r.rolle_navn IS NOT NULL),
                ARRAY[]::text[]
            ) AS roller
        FROM brugere b
        LEFT JOIN brugerroller br
            ON b.bruger_id = br.bruger_id
        LEFT JOIN roller r
            ON br.rolle_id = r.rolle_id
        WHERE b.brugernavn = %s
        GROUP BY b.bruger_id
    """

    with get_connection() as conn:
        user = conn.execute(query, (brugernavn,)).fetchone()

    if user is None:
        return None

    return {
        "bruger_id": user[0],
        "navn": user[1],
        "brugernavn": user[2],
        "adgangskode_hash": user[3],
        "roller": user[4]
    }


def get_user(bruger_id: int) -> dict | None:
    """Get a user and their roles from the database by user id.

    Returns the same dict as get_user_by_username, or None if the id does
    not exist. Used on every request to check the token's user and roles.
    """
    query = """
        SELECT
            b.bruger_id,
            b.navn,
            b.brugernavn,
            b.adgangskode_hash,
            COALESCE(
                array_agg(r.rolle_navn)
                FILTER (WHERE r.rolle_navn IS NOT NULL),
                ARRAY[]::text[]
            ) AS roller
        FROM brugere b
        LEFT JOIN brugerroller br
            ON b.bruger_id = br.bruger_id
        LEFT JOIN roller r
            ON br.rolle_id = r.rolle_id
        WHERE b.bruger_id = %s
        GROUP BY b.bruger_id
    """

    with get_connection() as conn:
        user = conn.execute(query, (bruger_id,)).fetchone()

    if user is None:
        return None

    return {
        "bruger_id": user[0],
        "navn": user[1],
        "brugernavn": user[2],
        "adgangskode_hash": user[3],
        "roller": user[4]
    }