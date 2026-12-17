import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from IPython.display import Image, display
from scipy import stats


def figure(fig: plt.Figure, nom: str) -> None:
    """Sauvegarde la figure dans figures/ (cree le dossier si absent) puis l'affiche."""
    os.makedirs("figures", exist_ok=True)
    output_file = os.path.join("figures", f"{nom}.png")
    fig.savefig(output_file, bbox_inches="tight", dpi=150)
    plt.close(fig)
    display(Image(filename=output_file))


def resume_univarie(s: pd.Series) -> pd.Series:
    """Calcule les statistiques descriptives univariees (classiques et robustes)."""
    x = s.dropna()
    if len(x) == 0:
        return pd.Series(dtype=float)

    q1, med, q3 = x.quantile([0.25, 0.5, 0.75])
    return pd.Series(
        {
            "n": len(x),
            "manquants": s.isna().sum(),
            "moyenne": x.mean(),
            "mediane": med,
            "ecart_type": x.std(),
            "IQR": q3 - q1,
            "MAD": stats.median_abs_deviation(x),
            "CV": x.std() / x.mean() if x.mean() != 0 else np.nan,
            "asymetrie": x.skew(),
            "aplatissement": x.kurt(),
            "min": x.min(),
            "max": x.max(),
        }
    )


def profil_par_rayon(df: pd.DataFrame, colonnes: list, min_n: int = 30):
    """Calcule les statistiques par rayon et isole les rayons sous le seuil min_n."""
    g = df.groupby("pnns_groups_1", observed=True)
    effectifs = g.size()

    rayons_ok = effectifs[effectifs >= min_n].index
    petits = effectifs[effectifs < min_n]

    def q25(x):
        return x.quantile(0.25)

    def q75(x):
        return x.quantile(0.75)

    resultat = (
        df[df["pnns_groups_1"].isin(rayons_ok)]
        .groupby("pnns_groups_1", observed=True)[colonnes]
        .agg(["median", q25, q75, "mean", "count"])
    )
    return resultat, petits


def cramers_v(contingency_table: pd.DataFrame) -> float:
    """Calcule le coefficient V de Cramer (association entre deux variables categorielles)."""
    chi2 = stats.chi2_contingency(contingency_table)[0]
    n = contingency_table.sum().sum()
    k = min(contingency_table.shape)
    if n == 0 or k <= 1:
        return 0.0
    return float(np.sqrt(chi2 / (n * (k - 1))))


def completude_par_groupe(
    df: pd.DataFrame, groupe: str, colonnes: list, min_n: int = 20
) -> pd.DataFrame:
    """Calcule les taux de remplissage (%) par groupe (rayon ou marque)."""
    counts = df[groupe].value_counts()
    groupes_valides = counts[counts >= min_n].index
    df_filtre = df[df[groupe].isin(groupes_valides)].copy()

    if len(df_filtre) == 0:
        return pd.DataFrame()

    df_filtre["fiches_completes"] = df_filtre[colonnes].notna().all(axis=1)
    df_filtre["presence_score"] = df_filtre["nutriscore_score"].notna()

    agg_dict = {col: (lambda x: x.notna().mean() * 100) for col in colonnes}
    agg_dict["fiches_completes"] = lambda x: x.mean() * 100
    agg_dict["presence_score"] = lambda x: x.mean() * 100

    grouped = df_filtre.groupby(groupe, observed=True)
    resultat = grouped.agg(agg_dict)
    resultat["n"] = grouped.size()

    nom_colonnes = {col: f"taux_{col}" for col in colonnes}
    nom_colonnes["fiches_completes"] = "taux_fiches_completes"
    nom_colonnes["presence_score"] = "taux_presence_score"
    resultat = resultat.rename(columns=nom_colonnes)

    ordre_colonnes = ["n"] + [c for c in resultat.columns if c != "n"]
    return resultat[ordre_colonnes]


def incoherences_metier(df: pd.DataFrame) -> pd.DataFrame:
    """Detecte les anomalies nutritionnelles et retourne un DataFrame de booleens."""
    inc_df = pd.DataFrame(index=df.index)

    inc_df["sucres_gt_glucides"] = (
        df["sugars_100g"] > df["carbohydrates_100g"]
    ).fillna(False)
    inc_df["satures_gt_lipides"] = (df["saturated-fat_100g"] > df["fat_100g"]).fillna(
        False
    )

    ecart_sel_sodium = (df["salt_100g"] - 2.5 * df["sodium_100g"]).abs()
    inc_df["sel_incoherent_sodium"] = (
        df["salt_100g"].notna() & df["sodium_100g"].notna() & (ecart_sel_sodium > 0.05)
    )

    fibres_nettoyees = df["fiber_100g"].fillna(0)
    energie_calculee = (
        9 * df["fat_100g"]
        + 4 * df["carbohydrates_100g"]
        + 4 * df["proteins_100g"]
        + 2 * fibres_nettoyees
    )
    ecart_energie = (df["energy-kcal_100g"] - energie_calculee).abs()
    inc_df["energie_incoherente"] = (
        df["energy-kcal_100g"].notna()
        & df["fat_100g"].notna()
        & df["carbohydrates_100g"].notna()
        & df["proteins_100g"].notna()
        & (ecart_energie > 150)
    )

    somme_macros = df[["fat_100g", "carbohydrates_100g", "proteins_100g"]].sum(axis=1)
    inc_df["energie_nulle_macros_presentes"] = (df["energy-kcal_100g"] == 0) & (
        somme_macros > 1.0
    )

    return inc_df


def correlations_nutriscore(
    df: pd.DataFrame, colonnes: list, cible: str, min_n: int = 30
) -> pd.DataFrame:
    """Calcule les correlations de Pearson et Spearman avec la cible."""
    lignes = []
    for col in colonnes:
        paire_valide = df[[col, cible]].dropna()
        n_paires = len(paire_valide)

        if n_paires >= min_n:
            r_pearson = paire_valide[col].corr(paire_valide[cible], method="pearson")
            rho_spearman = paire_valide[col].corr(
                paire_valide[cible], method="spearman"
            )
            lignes.append(
                {
                    "variable": col,
                    "n": n_paires,
                    "pearson": r_pearson,
                    "spearman": rho_spearman,
                    "abs_spearman": abs(rho_spearman),
                }
            )

    if not lignes:
        return pd.DataFrame()

    res_df = (
        pd.DataFrame(lignes)
        .set_index("variable")
        .sort_values(by="abs_spearman", ascending=False)
    )
    return res_df.drop(columns=["abs_spearman"])


def paires_redondantes(matrice: pd.DataFrame, seuil: float = 0.8) -> pd.DataFrame:
    """Identifie les paires de variables fortement correlees (|rho| >= seuil)."""
    lignes = []
    colonnes = matrice.columns
    for i in range(len(colonnes)):
        for j in range(i + 1, len(colonnes)):
            valeur = matrice.iloc[i, j]
            if abs(valeur) >= seuil:
                lignes.append(
                    {
                        "Var1": colonnes[i],
                        "Var2": colonnes[j],
                        "Correlation": valeur,
                    }
                )
    return pd.DataFrame(lignes)


def correlations_par_rayon(df: pd.DataFrame, colonne: str, cible: str) -> pd.DataFrame:
    """Calcule Pearson et Spearman par rayon (min 30 paires valides)."""
    lignes = []
    for rayon, sous_df in df.groupby("pnns_groups_1", observed=True):
        paire_valide = sous_df[[colonne, cible]].dropna()
        n_paires = len(paire_valide)

        if n_paires >= 30:
            r_pearson = paire_valide[colonne].corr(
                paire_valide[cible], method="pearson"
            )
            rho_spearman = paire_valide[colonne].corr(
                paire_valide[cible], method="spearman"
            )
            lignes.append(
                {
                    "rayon": rayon,
                    "n": n_paires,
                    "pearson": r_pearson,
                    "spearman": rho_spearman,
                }
            )

    return pd.DataFrame(lignes).set_index("rayon")


def zscore_robuste(s: pd.Series) -> pd.Series:
    """Calcule le Z-score robuste via la mediane et la MAD normalisee."""
    x = s.dropna()
    if len(x) == 0:
        return pd.Series(np.nan, index=s.index)

    med = x.median()
    mad = stats.median_abs_deviation(x, scale="normal")

    if mad == 0:
        res = pd.Series(np.nan, index=s.index)
        res[s == med] = 0.0
        intrus = s.notna() & (s != med)
        res[intrus] = np.sign(s[intrus] - med) * np.inf
        return res

    return (s - med) / mad


def extremes_restants(
    df: pd.DataFrame,
    colonnes: list,
    seuil: float = 3.5,
    ignorer_mad_nulle: bool = True,
) -> pd.DataFrame:
    """
    Identifie les valeurs extremes par rayon (> seuil MAD).
    Ecarte par defaut les colonnes ou MAD == 0 (zscore == inf).
    """
    rayon_col = "pnns_groups_1"
    records = []

    for rayon, group in df.groupby(rayon_col, observed=True):
        for col in colonnes:
            s_col = group[col]
            z = zscore_robuste(s_col)

            if ignorer_mad_nulle:
                idx_extremes = z[np.isfinite(z) & (z.abs() > seuil)].index
            else:
                idx_extremes = z[z.abs() > seuil].index

            for idx in idx_extremes:
                records.append(
                    {
                        "code": df.loc[idx, "code"],
                        "product_name": df.loc[idx, "product_name"],
                        "rayon": rayon,
                        "variable": col,
                        "valeur": df.loc[idx, col],
                        "zscore": z.loc[idx],
                        "abs_zscore": abs(z.loc[idx]),
                    }
                )

    if not records:
        return pd.DataFrame(
            columns=["code", "product_name", "rayon", "variable", "valeur", "zscore"]
        )

    res_df = pd.DataFrame(records).sort_values(by="abs_zscore", ascending=False)
    return res_df.drop(columns=["abs_zscore"])


def comparer_deux_groupes(a: pd.Series, b: pd.Series) -> dict:
    """Compare deux groupes independants (medianes, d de Cohen et test de Mann-Whitney U)."""
    a_clean = a.dropna().to_numpy()
    b_clean = b.dropna().to_numpy()

    n_a, n_b = len(a_clean), len(b_clean)

    if n_a == 0 or n_b == 0:
        return {
            "n_a": n_a,
            "n_b": n_b,
            "med_a": np.nan,
            "med_b": np.nan,
            "diff_med": np.nan,
            "cohen_d": np.nan,
            "p_value": np.nan,
        }

    med_a = float(np.median(a_clean))
    med_b = float(np.median(b_clean))

    var_a = np.var(a_clean, ddof=1) if n_a > 1 else 0.0
    var_b = np.var(b_clean, ddof=1) if n_b > 1 else 0.0

    if n_a + n_b > 2 and (var_a > 0 or var_b > 0):
        pooled_std = np.sqrt(((n_a - 1) * var_a + (n_b - 1) * var_b) / (n_a + n_b - 2))
        cohen_d = (
            float((np.mean(b_clean) - np.mean(a_clean)) / pooled_std)
            if pooled_std != 0
            else 0.0
        )
    else:
        cohen_d = 0.0

    try:
        _, p_value = stats.mannwhitneyu(a_clean, b_clean, alternative="two-sided")
        p_value = float(p_value)
    except ValueError:
        p_value = 1.0

    return {
        "n_a": n_a,
        "n_b": n_b,
        "med_a": med_a,
        "med_b": med_b,
        "diff_med": med_b - med_a,
        "cohen_d": cohen_d,
        "p_value": p_value,
    }
