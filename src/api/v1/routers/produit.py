from typing import Annotated

import pandas as pd
from fastapi import APIRouter, Depends, File, HTTPException, Path, UploadFile
from pydantic import AfterValidator

from src.api.core.dependencies import get_df, get_outils
from src.api.core.errors import ErrorResponse
from src.api.schemas.produit import (
    ProduitResponse,
    ScanResponse,
    ScoreResponse,
    SubstitutResponse,
    valider_code_barres,
)
from src.api.services import produit
from src.assistant_langchain.outils import CatalogueOutils

router = APIRouter()

# Définit une contrainte réutilisable sur le paramètre d'URL
CodeProduitPath = Annotated[
    str,
    Path(
        pattern=r"^[0-9]+$",
        description="Code-barres du produit",
        openapi_examples={
            "nutella": {
                "summary": "KING FUSION AU NUTELLA",
                "value": "2000000151282",
            },
        },
    ),
    AfterValidator(valider_code_barres),
]

REPONSES_COMMUNES = {
    401: {
        "model": ErrorResponse,
        "description": "Non authentifié (token JWT manquant, invalide ou expiré).",
        "content": {
            "application/json": {"example": {"detail": "Token invalide ou expiré"}}
        },
    },
    404: {
        "model": ErrorResponse,
        "description": "Produit introuvable dans le catalogue.",
        "content": {
            "application/json": {
                "example": {
                    "detail": "Le produit avec le code '0000000000000' est introuvable."
                }
            }
        },
    },
    422: {
        "description": "Paramètre invalide (le code-barres doit contenir uniquement des chiffres)."
    },
}


@router.get(
    "/{code}",
    response_model=ProduitResponse,
    summary="Consulter la fiche d'un produit",
    description="Retourne les informations générales d'un produit (nom, marque, rayon) à partir de son code-barres.",
    responses=REPONSES_COMMUNES,
)
def get_produit(
    code: CodeProduitPath,
    df: Annotated[pd.DataFrame, Depends(get_df)],
):
    return produit.get_produit_by_code(code, df)


@router.get(
    "/{code}/score",
    response_model=ScoreResponse,
    summary="Consulter le Nutri-Score d'un produit",
    description="Retourne la note Nutri-Score (A à E, ou null si non renseignée) d'un produit identifié par son code-barres.",
    responses=REPONSES_COMMUNES,
)
def get_produit_score(
    code: CodeProduitPath,
    df: Annotated[pd.DataFrame, Depends(get_df)],
):
    return produit.get_score_by_code(code, df)


@router.get(
    "/{code}/substituts",
    response_model=list[SubstitutResponse],
    summary="Suggérer des alternatives plus saines",
    description="Propose jusqu'à 3 alternatives nutritionnellement plus saines dans le même rayon que le produit demandé.",
    responses=REPONSES_COMMUNES,
)
def get_produit_substituts(
    code: CodeProduitPath,
    outils: Annotated[CatalogueOutils, Depends(get_outils)],
):
    return produit.get_substituts_by_code(code, outils)


@router.post(
    "/scanner",
    response_model=ScanResponse,
    summary="Scanner une étiquette produit ou un tableau nutritionnel",
    description=(
        "Analyse une photo via VLM pour extraire le code-barres, le nom ou les valeurs nutritionnelles, "
        "puis recherche la fiche dans le catalogue ou estime le Nutri-Score via LightGBM."
    ),
    responses={
        401: REPONSES_COMMUNES[401],
        422: {
            "description": "Fichier invalide (format non image) ou étiquette illisible."
        },
    },
)
async def post_produit_scanner(
    file: Annotated[
        UploadFile,
        File(description="Photo de l'étiquette ou du code-barres (JPG, PNG, WEBP)"),
    ],
    df: Annotated[pd.DataFrame, Depends(get_df)],
):
    if not file.content_type or not file.content_type.startswith("image/"):
        raise HTTPException(
            status_code=422,
            detail="Le fichier envoyé doit être une image (JPG, PNG, WEBP).",
        )

    contenu = await file.read()
    if not contenu:
        raise HTTPException(status_code=422, detail="Le fichier image est vide.")

    return produit.scan_produit_image(contenu, df)
