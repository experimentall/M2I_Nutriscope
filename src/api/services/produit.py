from io import BytesIO
import pandas as pd
from typing import List
from fastapi import HTTPException
from src.api.core.errors import ProduitNotFoundError
from src.api.schemas.produit import ProduitResponse, ScanResponse, ScoreResponse, SubstitutResponse
from src.langchain.outils import CatalogueOutils, formater_fiche
from src.scanner import chercher_produit

def _fetch_produit(code: str, df: pd.DataFrame) -> dict:
    produit = df.loc[df["code"].astype(str) == str(code)]

    if produit.empty:
        raise ProduitNotFoundError(code)
    
    # Remplace les NaN de pandas par None pour Pydantic
    produit = produit.iloc[0].where(pd.notnull(produit.iloc[0]), None).to_dict()

    return produit


def _fetch_substitute(code: str, outils: CatalogueOutils):
    outils_dict = {t.name: t for t in outils.obtenir_outils()}

    return outils_dict["suggest_substitutes"].invoke({"code": code})


def get_produit_by_code(code: str, df: pd.DataFrame) -> ProduitResponse:
    data = _fetch_produit(code, df)
    fiche = formater_fiche(data)

    return ProduitResponse(**fiche)


def get_score_by_code(code: str, df: pd.DataFrame) -> ScoreResponse:
    data = _fetch_produit(code, df)
    fiche_complete = formater_fiche(data)

    return ScoreResponse(
        code=fiche_complete["code"],
        nom=fiche_complete["nom"],
        marque=fiche_complete["marque"],
        rayon=fiche_complete["rayon"],
        nutriscore=fiche_complete["nutriscore"],
        bio=fiche_complete["bio"],
    )


def get_substituts_by_code(code: str, outils: CatalogueOutils) -> List[SubstitutResponse]:
    data = _fetch_substitute(code, outils)

    if data.get("statut") == "introuvable":
        raise ProduitNotFoundError(code)

    substituts = []
    for item in data.get("alternatives_saines", []):
        substituts.append(
            SubstitutResponse(
                code=item["code"],
                nom=item["nom"],
                marque=item["marque"],
                rayon=item["rayon"],
                nutriscore=item.get("nutriscore"),
                bio=item.get("bio", False),
                incomplet=item.get("incomplet", False),
                valeurs_100g=item.get("valeurs_100g", {}),
            )
        )

    return substituts


def scan_produit_image(contenu_image: bytes, df: pd.DataFrame) -> ScanResponse:
    resultat = chercher_produit(BytesIO(contenu_image))
    identifiant = resultat.get("identifiant", "")

    if not identifiant:
        raise HTTPException(
            status_code=422,
            detail="Impossible d'extraire un code-barres ou un nom de produit depuis cette image.",
        )

    est_code = identifiant.isdigit()
    fiche = None

    if est_code:
        try:
            fiche = get_produit_by_code(identifiant, df)
        except ProduitNotFoundError:
            pass

    return ScanResponse(
        identifiant=identifiant,
        est_code_barres=est_code,
        fiche_catalogue=fiche,
        mesures=resultat["mesures"],
    )
