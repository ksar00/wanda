import time

from joserfc import jwt
from auth.tokens import create_token, read_token, SECRET_KEY


def test_create_and_read_token():
    token = create_token(1)

    assert isinstance(token, str)
    assert read_token(token) == 1


def test_invalid_token():
    token = "dette_er_ikke_et_gyldigt_token"

    assert read_token(token) is None


def test_expired_token():
    payload = {
        "sub": "1",
        "exp": int(time.time()) - 10
    }

    token = jwt.encode({"alg": "HS256"}, payload, SECRET_KEY)

    assert read_token(token) is None
