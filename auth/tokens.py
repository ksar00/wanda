
import os
import time
from pathlib import Path

from apiflask import HTTPTokenAuth
from dotenv import load_dotenv
from joserfc import jwt
from joserfc.errors import JoseError
from joserfc.jwk import OctKey

from auth.users import get_user


# Henter SECRET_KEY fra database/.env
load_dotenv(Path(__file__).resolve().parent.parent / "database" / ".env")

secret = os.getenv("SECRET_KEY")

if not secret:
    raise RuntimeError("SECRET_KEY mangler i database/.env")

SECRET_KEY = OctKey.import_key(secret.encode("utf-8"))

# Tokenets levetid: 30 minutter
TOKEN_LIFETIME_SECONDS = 30 * 60

# Krævede oplysninger i JWT
REQUIRED_CLAIMS = jwt.JWTClaimsRegistry(
    exp={"essential": True},
    sub={"essential": True}
)

# Bearer authentication
auth = HTTPTokenAuth(scheme="Bearer")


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

    except (JoseError, ValueError, TypeError, KeyError):
        return None


@auth.verify_token
def verify_token(token: str) -> dict | None:
    """Henter brugeren fra databasen ved hver request."""

    user_id = read_token(token)

    if user_id is None:
        return None

    return get_user(user_id)


@auth.get_user_roles
def get_user_roles(user: dict) -> list[str]:
    """Returnerer brugerens roller fra databasen."""

    return user["roller"]
