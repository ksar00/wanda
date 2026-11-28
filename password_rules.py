import re

PASSWORD_PATTERN = re.compile(
    r"^(?=.*[a-zæøå])"
    r"(?=.*[A-ZÆØÅ])"
    r"(?=.*\d)"
    r"(?=.*[^\w\s])"
    r".{12,}$"
)

RULES_TEXT = "Mindst 12 tegn med stort og lille bogstav, tal og specialtegn (fx ! ? # %)."


def is_strong_password(password):
    """Return True if the password follows the rules (see RULES_TEXT)."""
    if not isinstance(password, str):
        return False
    return bool(PASSWORD_PATTERN.match(password))
