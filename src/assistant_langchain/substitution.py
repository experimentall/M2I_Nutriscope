import math
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

NUTRIENT_COLS = ["kcal", "lipides", "satures", "sucres", "sel", "fibres", "proteines"]
NUTRIENT_IMP_COLS = [f"{col}_imp" for col in NUTRIENT_COLS]

RENOMMAGE = {
    "code": "code",
    "product_name": "nom",
    "brands": "marque",
    "nutriscore_grade": "nutriscore",
    "energy-kcal_100g": "kcal",
    "fat_100g": "lipides",
    "saturated-fat_100g": "satures",
    "sugars_100g": "sucres",
    "salt_100g": "sel",
    "fiber_100g": "fibres",
    "proteins_100g": "proteines",
}
RAYONS_FR: dict[str, str] = {
    "sugary-snacks": "Snacks sucrés",
    "fish-meat-eggs": "Viandes, poissons et œufs",
    "milk-and-dairy-products": "Produits laitiers",
    "cereals-and-potatoes": "Céréales et féculents",
    "beverages": "Boissons",
}
ETIQUETTES_BIO = {"en:organic", "fr:ab-agriculture-biologique", "en:eu-organic"}
MAX_DISTANCE = 3.95  # Seuil au 90e percentile : exclut les candidats trop éloignés


def _est_valide(val) -> bool:
    """Vérifie qu'une valeur numérique n'est ni None ni NaN."""
    return val is not None and not (isinstance(val, float) and math.isnan(val))


def en_liste(valeur):
    """Convertit une cellule d'étiquettes (liste, tableau ou texte) en liste propre."""
    if not _est_valide(valeur):
        return []
    if isinstance(valeur, str):
        return [t.strip() for t in valeur.split(",") if t.strip()]
    return list(valeur)


def preparation_donnee(source_parquet):
    """Charge, nettoie et prépare le catalogue Parquet (colonnes brutes + colonnes imputées)."""
    source = Path(source_parquet)
    catalogue = pd.read_parquet(source).rename(columns=RENOMMAGE)

    # Extraction des métadonnées bio, sous-catégorie et rayon
    if "bio" not in catalogue.columns and "labels_tags" in catalogue.columns:
        catalogue["bio"] = catalogue["labels_tags"].apply(
            lambda v: bool(ETIQUETTES_BIO & set(en_liste(v)))
        )
    if (
        "sous_categorie" not in catalogue.columns
        and "categories_tags" in catalogue.columns
    ):
        catalogue["sous_categorie"] = catalogue["categories_tags"].apply(
            lambda v: (en_liste(v) or [None])[-1]
        )
    if "rayon" in catalogue.columns:
        catalogue["rayon"] = (
            catalogue["rayon"]
            .astype("string")
            .str.strip()
            .str.lower()
            .replace(RAYONS_FR)
        )

    # Normalisation du Nutri-Score (seules les lettres A-E sont conservées)
    catalogue["nutriscore"] = (
        catalogue["nutriscore"].astype(str).str.strip().str.upper()
    )
    catalogue.loc[~catalogue["nutriscore"].isin(list("ABCDE")), "nutriscore"] = np.nan
    catalogue["bio"] = catalogue["bio"].fillna(False).astype(bool)

    # Marquage des fiches incomplètes AVANT imputation pour l'affichage utilisateur
    catalogue["incomplet"] = (
        catalogue[NUTRIENT_COLS].isna().any(axis=1) | catalogue["nutriscore"].isna()
    )

    # Création des colonnes *_imp (médiane par sous-catégorie, puis globale) pour le calcul de distance
    for col in NUTRIENT_COLS:
        col_imp = f"{col}_imp"
        mediane_sous_cat = catalogue.groupby("sous_categorie")[col].transform("median")
        mediane_globale = catalogue[col].median()
        catalogue[col_imp] = (
            catalogue[col].fillna(mediane_sous_cat).fillna(mediane_globale)
        )

    # Suppression des lignes aux valeurs nutritionnelles physiquement impossibles
    somme_nutriments = (
        catalogue["lipides_imp"]
        + catalogue["sucres_imp"]
        + catalogue["proteines_imp"]
        + catalogue["fibres_imp"]
    )
    masque_impossible = (somme_nutriments > 100) | (catalogue["kcal_imp"] > 900)
    return catalogue.loc[~masque_impossible].reset_index(drop=True)


def compute_scales(enregistrements):
    """Calcule l'écart-type de chaque nutriment imputé pour normaliser la distance euclidienne."""
    complets = [
        p
        for p in enregistrements
        if all(_est_valide(p.get(col)) for col in NUTRIENT_IMP_COLS)
    ]
    if not complets:
        return {col: 1.0 for col in NUTRIENT_IMP_COLS}

    n = len(complets)
    scales = {}
    for col in NUTRIENT_IMP_COLS:
        valeurs = [p[col] for p in complets]
        moyenne = sum(valeurs) / n
        variance = sum((v - moyenne) ** 2 for v in valeurs) / n
        ecart_type = math.sqrt(variance)
        scales[col] = (
            ecart_type if ecart_type > 0 else 1.0
        )  # Évite la division par zéro

    return scales


def filter_candidates(produit_scanne, enregistrements):
    """Filtre les produits du même rayon et de la même sous-catégorie (hors produit scanné)."""
    candidats = []
    ref_code = produit_scanne.get("code")
    ref_rayon = produit_scanne.get("rayon")
    ref_subcat = produit_scanne.get("sous_categorie")

    for p in enregistrements:
        if p.get("code") == ref_code:
            continue
        if p.get("rayon") != ref_rayon or p.get("sous_categorie") != ref_subcat:
            continue
        if not all(_est_valide(p.get(col)) for col in NUTRIENT_IMP_COLS):
            continue
        candidats.append(p)

    return candidats


def _calculer_distance(prod_a: dict, prod_b: dict, scales: dict) -> float:
    """Calcule la distance euclidienne normalisée sur les colonnes imputées."""
    somme_carres = sum(
        ((prod_a[col] - prod_b[col]) / scales[col]) ** 2 for col in NUTRIENT_IMP_COLS
    )
    return math.sqrt(somme_carres)


def rank_candidates(produit_scanne, candidats, scales, prefer_bio=False):
    """Trie les candidats par : 1) label bio, 2) meilleur Nutri-Score, 3) distance minimale."""
    ref_bio = produit_scanne.get("bio", False)
    mapping_nutri = {"A": 0, "B": 1, "C": 2, "D": 3, "E": 4}

    for c in candidats:
        c["distance"] = _calculer_distance(produit_scanne, c, scales)

    def cle_tri(cand):
        critere_bio = (
            0 if (not (prefer_bio and ref_bio) or cand.get("bio", False)) else 1
        )
        grade = str(cand.get("nutriscore", "")).strip().upper()
        rang_nutri = mapping_nutri.get(grade, 99)
        return (critere_bio, rang_nutri, cand["distance"])

    return sorted(candidats, key=cle_tri)


def filtrer_sucres(
    produit_scanne: dict, suggestions: list, tolerance: float = 0.0
) -> list:
    """Écarte les alternatives plus sucrées que le produit d'origine (+ tolérance)."""
    sucres_origine = produit_scanne.get("sucres_imp")
    if not _est_valide(sucres_origine):
        sucres_origine = 0.0

    seuil_maximal = sucres_origine * (1.0 + tolerance)
    return [
        s
        for s in suggestions
        if _est_valide(s.get("sucres_imp")) and s["sucres_imp"] <= seuil_maximal
    ]


def suggest_substitutes(
    code: str,
    enregistrements: list[dict[str, Any]],
    k: int = 3,
    max_distance: float = MAX_DISTANCE,
    scales: Any | None = None,
) -> list:
    """Retourne jusqu'à k alternatives plus saines, proches nutritionnellement et non plus sucrées."""
    produit_scanne = next((p for p in enregistrements if p.get("code") == code), None)
    if not produit_scanne:
        return []

    if not all(_est_valide(produit_scanne.get(col)) for col in NUTRIENT_IMP_COLS):
        return []

    if scales is None:
        scales = compute_scales(enregistrements)

    candidats = filter_candidates(produit_scanne, enregistrements)
    candidats_classes = rank_candidates(
        produit_scanne, candidats, scales, prefer_bio=produit_scanne.get("bio", False)
    )

    mapping_nutri = {"A": 0, "B": 1, "C": 2, "D": 3, "E": 4}
    grade_ref = str(produit_scanne.get("nutriscore", "")).strip().upper()
    rang_reference = mapping_nutri.get(grade_ref, 99)

    # Garde uniquement les produits au Nutri-Score strictement meilleur et dans le rayon de distance
    suggestions_initiales = [
        c
        for c in candidats_classes
        if mapping_nutri.get(str(c.get("nutriscore", "")).strip().upper(), 99)
        < rang_reference
        and c.get("distance", 0.0) <= max_distance
    ]

    suggestions_valides = filtrer_sucres(
        produit_scanne, suggestions_initiales, tolerance=0.0
    )

    return suggestions_valides[:k]
