import re

# Krav: mindst 12 tegn, lille bogstav, stort bogstav, tal og specialtegn
PASSWORD_PATTERN = re.compile(
    r"^(?=.*[a-zæøå])"    # mindst ét lille bogstav
    r"(?=.*[A-ZÆØÅ])"     # mindst ét stort bogstav
    r"(?=.*\d)"           # mindst ét tal
    r"(?=.*[^\w\s])"      # mindst ét specialtegn (fx ! ? # %)
    r".{12,}$"            # mindst 12 tegn
)

RULES_TEXT = "Mindst 12 tegn med stort og lille bogstav, tal og specialtegn (fx ! ? # %)."


def is_strong_password(password):
    """Return True if the password follows the rules (see RULES_TEXT)."""
    if not isinstance(password, str):
        return False
    return bool(PASSWORD_PATTERN.match(password))
