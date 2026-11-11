
import os
import time

from pathlib import Path

from apiflask import HTTPTokenAuth
from joserfc import jwt
from joserfc.errors import JoseError
from joserfc.jwk import OctKey
from dotenv import load_dotenv

from werkzeug.security import check_password_hash

from auth.users import get_user, get_user_by_username


load_dotenv(Path(__file__).resolve().parent.parent / "database" / ".env")

TOKEN_LIFETIME_SECONDS = 30 * 60

SECRET_KEY = OctKey.import_key(
    os.environ["SECRET_KEY"]
)

REQUIRED_CLAIMS = jwt.JWTClaimsRegistry(
    exp={"essential": True},
    sub={"essential": True}
)

auth = HTTPTokenAuth(scheme="Bearer")


def check_login(username: str, password: str) -> dict | None:
    """Kontrollerer brugerens loginoplysninger."""

    user = get_user_by_username(username)

    if user is None:
        return None

    if not check_password_hash(
        user["adgangskode_hash"],
        password
    ):
        return None

    return user


def create_token(user_id: int) -> str:
    """Opretter et JWT-token med 30 minutters levetid."""

    payload = {
        "sub": str(user_id),
        "exp": int(time.time()) + TOKEN_LIFETIME_SECONDS
    }

    return jwt.encode(
        {"alg": "HS256"},
        payload,
        SECRET_KEY
    )


def read_token(token: str) -> int | None:
    """Kontrollerer token og returnerer brugerens ID."""

    try:
        claims = jwt.decode(token, SECRET_KEY).claims
        REQUIRED_CLAIMS.validate(claims)

        return int(claims["sub"])

    except (JoseError, ValueError, TypeError):
        return None


@auth.verify_token
def verify_token(token: str) -> dict | None:
    """Kontrollerer token og henter brugeren fra databasen."""

    user_id = read_token(token)

    if user_id is None:
        return None

    return get_user(user_id)


@auth.get_user_roles
def get_user_roles(user: dict) -> list[str]:
    """Returnerer brugerens roller."""

    return user["roller"]
