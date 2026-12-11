import pandas as pd

N_TRIALS = 30

def derived_features(X: pd.DataFrame) -> pd.DataFrame:
    X = X.copy()

    # Ratio : Part des sucres par rapport aux glucides totaux
    X["sugar_to_carbs_ratio"] = X["sugars_100g"] / (
        X["carbohydrates_100g"] + 1e-5
    )

    # Ratio : Part des graisses saturées par rapport aux lipides totaux
    X["sat_to_total_fat_ratio"] = X["saturated-fat_100g"] / (
        X["fat_100g"] + 1e-5
    )

    # Écart d'énergie (Formule d'Atwater pour les kcal)
    fibers = X["fiber_100g"].fillna(0)
    energy_calculated_kcal = (
        (4 * X["proteins_100g"])
        + (4 * X["carbohydrates_100g"])
        + (9 * X["fat_100g"])
        + (2 * fibers)
    )
    X["energy_kcal_error"] = energy_calculated_kcal - X["energy-kcal_100g"]

    return X
