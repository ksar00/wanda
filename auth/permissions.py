from auth.tokens import auth


def require_role(role: str):
    """Kontrollerer om brugeren har den nødvendige rolle."""

    return auth.login_required(
        roles=[role]
    )