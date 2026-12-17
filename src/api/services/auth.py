from fastapi import HTTPException, status

from src.api.core.security import create_access_token
from src.api.schemas.auth import TokenResponse


def authenticate_user(username: str, password: str) -> TokenResponse:
    if username.strip() != "admin" or password != "secret":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Identifiants invalides",
            headers={
                "WWW-Authenticate": "Bearer"
            },  # norme HTTP/OAuth2 lors d'un échec de connexion 401
        )

    token = create_access_token(subject=username.strip())
    return TokenResponse(access_token=token)
