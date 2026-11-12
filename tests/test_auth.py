from auth.login import check_login


def test_correct_login():
    user = check_login("test", "Test1234!")

    assert user is not None
    assert user["brugernavn"] == "test"


def test_wrong_password():
    user = check_login("test", "Forkert123!")

    assert user is None


def test_unknown_user():
    user = check_login("ukendt_bruger", "Test1234!")

    assert user is None
