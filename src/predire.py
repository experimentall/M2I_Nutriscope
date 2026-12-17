import re
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.pipeline import Pipeline

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

FEATURES_NUMERIQUES = [
    "nova_group",
    "additives_n",
    "energy-kcal_100g",
    "fat_100g",
    "saturated-fat_100g",
    "carbohydrates_100g",
    "sugars_100g",
    "proteins_100g",
    "salt_100g",
    "fiber_100g",
    "fruits-vegetables-legumes_100g",
]

FEATURES_CATEGORIELLES = [
    "pnns_groups_1",
    "pnns_groups_2",
]

FEATURES_ATTENDUES = FEATURES_NUMERIQUES + FEATURES_CATEGORIELLES

DEFAULT_MODEL_PATH = PROJECT_ROOT / "models" / "LightGBM_nutriscope.pkl"
_MODELE_CACHE: Pipeline | None = None


def charger_modele(model_path: str | Path = DEFAULT_MODEL_PATH) -> Pipeline:
    """Charge le pipeline LightGBM sauvegardé (avec mise en cache en mémoire)."""
    global _MODELE_CACHE

    if _MODELE_CACHE is None:
        chemin = Path(model_path)
        if not chemin.is_file():
            raise FileNotFoundError(
                f"Modèle introuvable : {chemin}. Exécutez d'abord l'entraînement."
            )
        _MODELE_CACHE = joblib.load(chemin)

    return _MODELE_CACHE


def predire_nutriscore(
    donnees: dict | pd.DataFrame,
    model_path: str | Path = DEFAULT_MODEL_PATH,
) -> dict | list[dict]:
    """Prédit le Nutri-Score (note + probabilités) à partir d'un produit (dict) ou d'un DataFrame."""
    pipeline = charger_modele(model_path)
    est_unitaire = isinstance(donnees, dict)

    df_entree = pd.DataFrame([donnees]) if est_unitaire else donnees.copy()

    for col in FEATURES_NUMERIQUES:
        if col not in df_entree.columns:
            df_entree[col] = np.nan
        df_entree[col] = pd.to_numeric(df_entree[col], errors="coerce").astype(
            "float64"
        )

    for col in FEATURES_CATEGORIELLES:
        if col not in df_entree.columns:
            df_entree[col] = None
        # Force le type object (chaîne ou None) pour éviter le conflit float/str dans OneHotEncoder
        df_entree[col] = (
            df_entree[col].where(df_entree[col].notna(), None).astype("object")
        )

    df_entree = df_entree[FEATURES_ATTENDUES]

    predictions = pipeline.predict(df_entree)
    probabilites = pipeline.predict_proba(df_entree)
    classes = list(pipeline.classes_)

    resultats = []
    for pred, probas in zip(predictions, probabilites):
        probas_dict = {str(cls): round(float(p), 4) for cls, p in zip(classes, probas)}
        resultats.append(
            {
                "nutriscore_predit": str(pred),
                "confiance": round(float(max(probas)), 4),
                "probabilites": probas_dict,
            }
        )

    return resultats[0] if est_unitaire else resultats


MAPPING_SCANNER_VERS_MODELE = {
    "kcal": "energy-kcal_100g",
    "lipides": "fat_100g",
    "satures": "saturated-fat_100g",
    "glucides": "carbohydrates_100g",
    "sucres": "sugars_100g",
    "fibres": "fiber_100g",
    "proteines": "proteins_100g",
    "sel": "salt_100g",
}


# Mise à l'échelle des portions vers 100 g (ou 100 ml) pour le modèle de prédiction
def calculer_facteur_100g(base: str | None) -> float:
    """Extrait le grammage/volume de la base (ex: '30 g', '1 portion (25g)', '100 ml') et renvoie le multiplicateur vers 100."""
    if not base:
        return 1.0

    # Cherche un nombre (entier ou décimal avec point/virgule) suivi de g, gr ou ml
    match = re.search(r"(\d+(?:[.,]\d+)?)\s*(?:g|gr|ml)\b", base.lower())
    if not match:
        return 1.0

    quantite = float(match.group(1).replace(",", "."))
    if quantite <= 0 or quantite == 100.0:
        return 1.0

    return 100.0 / quantite


def predire_depuis_scan(
    nutriments: dict,
    base: str | None = "100 g",
    inferieur_a: list[str] | None = None,
    model_path: str | Path = DEFAULT_MODEL_PATH,
) -> dict:
    """Convertit les nutriments (avec mise à l'échelle vers 100 g/ml si besoin) et prédit le Nutri-Score."""
    facteur = calculer_facteur_100g(base)
    cles_inferieures = set(inferieur_a or [])
    donnees_modele = {}

    for cle_scan, col_modele in MAPPING_SCANNER_VERS_MODELE.items():
        val = nutriments.get(cle_scan)
        if val is not None:
            valeur_numerique = float(val)
            # Si la valeur est précédée de '<' (ex: < 0.5g), on prend la médiane (seuil / 2)
            if cle_scan in cles_inferieures:
                valeur_numerique *= 0.5
            donnees_modele[col_modele] = valeur_numerique * facteur
        else:
            donnees_modele[col_modele] = np.nan

    resultat = predire_nutriscore(donnees_modele, model_path=model_path)
    resultat["facteur_conversion_100g"] = round(facteur, 4)
    resultat["valeurs_approximees"] = list(cles_inferieures)

    return resultat
