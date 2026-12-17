from typing import Annotated

from fastapi import APIRouter, Depends
from fastapi.security import OAuth2PasswordRequestForm

from src.api.core.errors import ErrorResponse
from src.api.schemas.auth import TokenResponse
from src.api.services import auth

router = APIRouter()


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Authentifier un utilisateur et obtenir un token JWT",
    description=(
        "Vérifie les identifiants envoyés au format formulaire OAuth2 (`username` et `password`) "
        "et retourne un jeton d'accès JWT valide pour interroger les routes protégées."
    ),
    responses={
        401: {
            "model": ErrorResponse,
            "description": "Identifiants invalides (nom d'utilisateur ou mot de passe incorrect).",
            "content": {
                "application/json": {"example": {"detail": "Identifiants invalides"}}
            },
        },
        422: {
            "description": "Données de formulaire manquantes ou mal formées (`username` et `password` requis).",
        },
    },
)
def login(form_data: Annotated[OAuth2PasswordRequestForm, Depends()]):
    return auth.authenticate_user(form_data.username, form_data.password)
