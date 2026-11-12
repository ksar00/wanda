from werkzeug.security import generate_password_hash, check_password_hash


def test_password_hash():
    password = "Test1234!"

    password_hash = generate_password_hash(password)

    assert password_hash != password
    assert check_password_hash(password_hash, password)


def test_wrong_password():
    password = "Test1234!"

    password_hash = generate_password_hash(password)

    assert not check_password_hash(password_hash, "Forkert123!")
