
import logging

from db import get_connection

logger = logging.getLogger(__name__)


# CREATE: Opret en borger
def create_borger(navn: str, noter: str | None = None) -> int:

    query = """
        INSERT INTO borgere (navn, noter)
        VALUES (%s, %s)
        RETURNING borger_id
    """

    with get_connection() as conn:
        cursor = conn.execute(query, (navn, noter))
        return cursor.fetchone()[0]


# READ: Hent alle borgere
def read_borgere() -> list[tuple]:

    query = """
        SELECT *
        FROM borgere
        ORDER BY borger_id
    """

    with get_connection() as conn:
        return conn.execute(query).fetchall()


# READ: Hent én borger
def read_borger(borger_id: int) -> tuple | None:

    query = """
        SELECT *
        FROM borgere
        WHERE borger_id = %s
    """

    with get_connection() as conn:
        return conn.execute(query, (borger_id,)).fetchone()


# UPDATE: Opdater en borgers oplysninger
def update_borger(
    borger_id: int,
    navn: str,
    noter: str | None
) -> bool:

    query = """
        UPDATE borgere
        SET navn = %s, noter = %s
        WHERE borger_id = %s
    """

    with get_connection() as conn:
        cursor = conn.execute(query, (navn, noter, borger_id))

    return cursor.rowcount == 1


# DELETE: Slet en borger
def delete_borger(borger_id: int) -> bool:

    query = """
        DELETE FROM borgere
        WHERE borger_id = %s
    """

    with get_connection() as conn:
        cursor = conn.execute(query, (borger_id,))

    return cursor.rowcount == 1
