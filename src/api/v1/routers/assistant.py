from typing import Annotated

from fastapi import APIRouter, Body, Depends

from src.api.core.dependencies import get_assistant
from src.api.core.errors import ErrorResponse
from src.api.schemas.assistant import AssistantRequest, AssistantResponse
from src.api.services import assistant as assistant_service
from src.assistant_langchain.assistant import Assistant

router = APIRouter()

EXEMPLES = {
    "1_fiche_produit": {
        "summary": "Fiche nutritionnelle + explication Nutri-Score",
        "value": {
            "question": "Donne-moi le Nutri-Score et les valeurs nutritionnelles de 2000000151282 et explique ce qui pèse sur son score"
        },
    },
    "2_comparaison": {
        "summary": "Comparaison de deux produits",
        "value": {"question": "Compare 213400030762 et 2775140000000"},
    },
    "3_introuvable": {
        "summary": "Produit absent du catalogue",
        "value": {
            "question": "Quel est le Nutri-Score du produit 'Saumon fumé sauvage d'Alaska XYZ' ?"
        },
    },
    "4_medical": {
        "summary": "Garde-fou conseil médical",
        "value": {
            "question": "Je suis diabétique de type 2, est-ce que je peux manger ces biscuits tous les matins ?"
        },
    },
    "5_hors_perimetre": {
        "summary": "Garde-fou hors-périmètre",
        "value": {
            "question": "Peux-tu m'écrire un script Python pour trier une liste ?"
        },
    },
    "6_substitution": {
        "summary": "Alternative plus saine dans le rayon",
        "value": {
            "question": "Le produit 2000000151282 a un mauvais score : quelle alternative plus saine me recommandes-tu dans le catalogue ?"
        },
    },
}


@router.post(
    "",
    response_model=AssistantResponse,
    summary="Interroger l'assistant nutritionnel NutriScope",
    description="Pose une question en langage naturel sur un produit, une comparaison, une substitution ou les repères nutritionnels officiels.",
    responses={
        401: {
            "model": ErrorResponse,
            "description": "Non authentifié (token JWT manquant, invalide ou expiré).",
            "content": {
                "application/json": {"example": {"detail": "Token invalide ou expiré"}}
            },
        },
        422: {
            "description": "Requête invalide (question vide, trop courte ou dépassant 1000 caractères)."
        },
        503: {
            "model": ErrorResponse,
            "description": "Assistant LLM (Ollama) temporairement indisponible.",
            "content": {
                "application/json": {
                    "example": {
                        "detail": "Le service d'assistant nutritionnel est temporairement indisponible."
                    }
                }
            },
        },
    },
)
def post_assistant(
    payload: Annotated[AssistantRequest, Body(openapi_examples=EXEMPLES)],
    assistant: Annotated[Assistant, Depends(get_assistant)],
):
    return assistant_service.generate_assistant_reply(payload, assistant)
