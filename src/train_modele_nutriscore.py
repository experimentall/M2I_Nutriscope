import os
import sys
import time
from pathlib import Path

import joblib
import pandas as pd
from lightgbm import LGBMClassifier
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.metrics import accuracy_score, f1_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import FunctionTransformer, OneHotEncoder, StandardScaler

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.classification_lib import derived_features

# Hyperparamètres retenus suite à la recherche Optuna
BEST_PARAMS = {
    "n_estimators": 315,
    "max_depth": 11,
    "num_leaves": 105,
    "learning_rate": 0.08726260805509282,
    "min_child_samples": 14,
}


def get_data_path() -> str:
    """Résout dynamiquement le chemin vers le dernier export Parquet ou PARQUET_SOURCE."""
    exports = sorted(
        (PROJECT_ROOT / "data/exports").glob("features_nutriscore_*.parquet")
    )
    source = str(exports[-1]) if exports else os.getenv("PARQUET_SOURCE")
    if not source or not Path(source).is_file():
        raise FileNotFoundError(
            "Aucun fichier features_nutriscore_*.parquet trouvé dans data/exports/ "
            "et variable PARQUET_SOURCE non définie ou invalide."
        )
    return source


def build_pipeline(best_params: dict) -> Pipeline:
    """Construit le pipeline complet (prétraitement + LightGBM optimisé)."""
    features_num = [
        "nova_group",
        "additives_n",
        "energy-kcal_100g",
        "fat_100g",
        "saturated-fat_100g",
        "carbohydrates_100g",
        "sugars_100g",
        "proteins_100g",
        "salt_100g",
    ]
    features_num_opt = ["fiber_100g", "fruits-vegetables-legumes_100g"]
    features_cat = ["pnns_groups_1", "pnns_groups_2"]

    preprocessor = ColumnTransformer(
        [
            (
                "numeric",
                Pipeline(
                    [
                        (
                            "feature_engineering",
                            FunctionTransformer(derived_features, validate=False),
                        ),
                        (
                            "imputer",
                            SimpleImputer(strategy="median", add_indicator=True),
                        ),
                        ("scaler", StandardScaler()),
                    ]
                ),
                features_num + features_num_opt,
            ),
            (
                "categorial",
                OneHotEncoder(handle_unknown="ignore", min_frequency=0.01),
                features_cat,
            ),
        ]
    )

    model = LGBMClassifier(
        random_state=42,
        verbosity=-1,
        n_jobs=-1,
        **best_params,
    )

    return Pipeline(
        [
            ("preprocessor", preprocessor),
            ("model", model),
        ]
    )


def main() -> None:
    data_path = get_data_path()
    print(f"Chargement des données depuis : {data_path}")
    df = pd.read_parquet(data_path)
    df["nutriscore_grade"] = df["nutriscore_grade"].str.upper()

    features = [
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
        "pnns_groups_1",
        "pnns_groups_2",
    ]
    target = "nutriscore_grade"

    # Garde-fou anti-fuite
    assert "nutriscore_score" not in features, (
        "FUITE DETECTEE : nutriscore_score interdit"
    )

    X_train = df[df["split"] == "train"][features]
    y_train = df[df["split"] == "train"][target]
    X_test = df[df["split"] == "test"][features]
    y_test = df[df["split"] == "test"][target]

    pipeline = build_pipeline(BEST_PARAMS)

    print("Entraînement du pipeline LightGBM sur le jeu d'entraînement...")
    t0 = time.time()
    pipeline.fit(X_train, y_train)
    fit_duration = time.time() - t0
    print(f"Entraînement terminé en {fit_duration:.2f} s.")

    # Vérification rapide sur le jeu de test
    y_pred = pipeline.predict(X_test)
    f1 = f1_score(y_test, y_pred, average="macro")
    acc = accuracy_score(y_test, y_pred)
    print(f"Validation Test -> F1 Macro : {f1:.4f} | Accuracy : {acc:.4f}")

    # Sauvegarde du modèle sérialisé
    models_dir = PROJECT_ROOT / "models"
    models_dir.mkdir(parents=True, exist_ok=True)
    model_path = models_dir / "LightGBM_nutriscope.pkl"

    joblib.dump(pipeline, model_path)
    size_mb = model_path.stat().st_size / (1024 * 1024)
    print(f"Modèle sauvegardé dans : {model_path} ({size_mb:.2f} Mo)")


if __name__ == "__main__":
    main()
