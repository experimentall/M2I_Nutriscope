import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

COULEURS_GRADE = {
    "a": "#038141",
    "b": "#85BB2F",
    "c": "#FECB02",
    "d": "#EE8100",
    "e": "#E63E11",
}
COULEUR_PRIMAIRE = "#1f4e78"
COULEUR_ACCENT = "#d95f02"
COULEUR_NEUTRE = "#b0bec5"

LABELS_RAYONS = {
    "Sugary snacks": "Snacks sucrés",
    "Fish Meat Eggs": "Viandes, Poissons, Oeufs",
    "Cereals and potatoes": "Céréales et féculents",
    "Milk and dairy products": "Produits laitiers",
    "Beverages": "Boissons",
}


def _styliser_axe(ax: plt.Axes) -> None:
    """Applique un style epure (sans bordures haute/droite ni grille)."""
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#cccccc")
    ax.spines["bottom"].set_color("#cccccc")
    ax.grid(False)
    ax.tick_params(colors="#333333", labelsize=9.5)


def plot_nutriscore_par_rayon(df: pd.DataFrame) -> plt.Figure:
    """Graphique 1 : Repartition des grades Nutri-Score par rayon (barres empilees 100%)."""
    df_valide = df[df["nutriscore_grade"].isin(list("abcde"))].copy()
    df_valide["rayon_fr"] = (
        df_valide["pnns_groups_1"].map(LABELS_RAYONS).fillna(df_valide["pnns_groups_1"])
    )

    ct = (
        pd.crosstab(
            df_valide["rayon_fr"], df_valide["nutriscore_grade"], normalize="index"
        )
        * 100
    )
    ct = ct[["a", "b", "c", "d", "e"]]
    ct = ct.loc[(ct["d"] + ct["e"]).sort_values(ascending=True).index]

    fig, ax = plt.subplots(figsize=(9, 4.8))
    left = np.zeros(len(ct))

    for grade in ["a", "b", "c", "d", "e"]:
        valeurs = ct[grade].to_numpy()
        ax.barh(
            ct.index,
            valeurs,
            left=left,
            color=COULEURS_GRADE[grade],
            edgecolor="white",
            height=0.62,
            label=grade.upper(),
        )
        for i, val in enumerate(valeurs):
            if val >= 7:
                couleur_txt = "white" if grade in ["a", "d", "e"] else "#222222"
                ax.text(
                    left[i] + val / 2,
                    i,
                    f"{val:.0f}%",
                    va="center",
                    ha="center",
                    color=couleur_txt,
                    fontsize=8.5,
                    fontweight="bold",
                )
        left += valeurs

    _styliser_axe(ax)
    ax.set_xlim(0, 100)
    ax.set_xlabel("Part des produits (%)", fontsize=10, color="#333333")
    ax.set_title(
        "Plus de 80 % des snacks sucrés sont notés D ou E",
        fontsize=12,
        fontweight="bold",
        loc="left",
        pad=38,
        color="#111111",
    )
    ax.legend(
        title="Nutri-Score",
        ncol=5,
        frameon=False,
        bbox_to_anchor=(0.0, 1.01),
        loc="lower left",
        fontsize=9,
        title_fontsize=9,
    )
    fig.tight_layout()
    return fig


def plot_sucres_par_rayon(df: pd.DataFrame) -> plt.Figure:
    """Graphique 2 : Distribution des sucres par rayon (boxplots horizontaux)."""
    df_sub = df[["pnns_groups_1", "sugars_100g"]].dropna().copy()
    df_sub["rayon_fr"] = (
        df_sub["pnns_groups_1"].map(LABELS_RAYONS).fillna(df_sub["pnns_groups_1"])
    )

    ordre = (
        df_sub.groupby("rayon_fr")["sugars_100g"]
        .median()
        .sort_values(ascending=True)
        .index.tolist()
    )
    donnees = [
        df_sub.loc[df_sub["rayon_fr"] == r, "sugars_100g"].to_numpy() for r in ordre
    ]

    fig, ax = plt.subplots(figsize=(9, 4.3))
    bp = ax.boxplot(
        donnees,
        vert=False,
        tick_labels=ordre,
        showfliers=False,
        patch_artist=True,
        widths=0.55,
    )

    for i, box in enumerate(bp["boxes"]):
        is_top = i == len(ordre) - 1
        box.set_facecolor(COULEUR_ACCENT if is_top else "#cfd8dc")
        box.set_edgecolor("#455a64")
    for median in bp["medians"]:
        median.set_color("#111111")
        median.set_linewidth(2)

    max_whisker = max(w.get_xdata()[1] for w in bp["whiskers"])
    pos_x_texte = max_whisker + 2.5

    for i, r in enumerate(ordre):
        med = float(np.median(donnees[i]))
        ax.text(
            pos_x_texte,
            i + 1,
            f"Médiane : {med:.1f} g",
            va="center",
            ha="left",
            fontsize=9,
            fontweight="bold",
            color=COULEUR_ACCENT if i == len(ordre) - 1 else "#333333",
        )

    _styliser_axe(ax)
    ax.set_xlim(-2, pos_x_texte + 18)
    ax.set_xlabel("Sucres pour 100 g (g)", fontsize=10, color="#333333")
    ax.set_title(
        "Les snacks sucrés affichent 35 g de sucres médians, 7x plus que les autres rayons",
        fontsize=11.5,
        fontweight="bold",
        loc="left",
        pad=14,
        color="#111111",
    )
    fig.tight_layout()
    return fig


def plot_sel_median_par_rayon(df: pd.DataFrame) -> plt.Figure:
    """Graphique 3 : Sel median par rayon (barres horizontales)."""
    df_sub = df[["pnns_groups_1", "salt_100g"]].dropna().copy()
    df_sub["rayon_fr"] = (
        df_sub["pnns_groups_1"].map(LABELS_RAYONS).fillna(df_sub["pnns_groups_1"])
    )

    med_sel = (
        df_sub.groupby("rayon_fr")["salt_100g"].median().sort_values(ascending=True)
    )

    fig, ax = plt.subplots(figsize=(9, 4.2))
    couleurs = [
        COULEUR_PRIMAIRE if v >= 0.8 else COULEUR_NEUTRE for v in med_sel.values
    ]
    bars = ax.barh(med_sel.index, med_sel.values, color=couleurs, height=0.58)

    for bar in bars:
        w = bar.get_width()
        ax.text(
            w + 0.03,
            bar.get_y() + bar.get_height() / 2,
            f"{w:.2f} g",
            va="center",
            ha="left",
            fontsize=9.5,
            fontweight="bold",
            color="#222222",
        )

    _styliser_axe(ax)
    ax.set_xlim(0, med_sel.max() * 1.2)
    ax.set_xlabel("Teneur médiane en sel (g / 100 g)", fontsize=10, color="#333333")
    ax.set_title(
        "Viandes, poissons et céréales concentrent les apports en sel du catalogue",
        fontsize=11.5,
        fontweight="bold",
        loc="left",
        pad=14,
        color="#111111",
    )
    fig.tight_layout()
    return fig


def plot_sucres_selon_nova(df: pd.DataFrame) -> plt.Figure:
    """Graphique 4 : Comparaison des sucres medians entre produits peu transformes et ultra-transformes."""
    nova = pd.to_numeric(df["nova_group"], errors="coerce")
    med_12 = df.loc[nova.isin([1, 2]), "sugars_100g"].median()
    med_4 = df.loc[nova == 4, "sugars_100g"].median()

    labels = [
        "Peu ou pas transformés\n(NOVA 1 & 2)",
        "Aliments ultra-transformés\n(NOVA 4)",
    ]
    valeurs = [med_12, med_4]

    fig, ax = plt.subplots(figsize=(7.5, 4.5))
    bars = ax.bar(labels, valeurs, color=["#2e7d32", COULEUR_ACCENT], width=0.45)

    for bar in bars:
        h = bar.get_height()
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            h + 0.4,
            f"{h:.1f} g",
            ha="center",
            va="bottom",
            fontsize=11,
            fontweight="bold",
            color="#111111",
        )

    _styliser_axe(ax)
    ax.set_ylim(0, max(valeurs) * 1.25)
    ax.set_ylabel("Sucres médians (g / 100 g)", fontsize=10, color="#333333")
    ax.tick_params(axis="x", pad=6, labelsize=9.5)
    ax.set_title(
        "Les produits ultra-transformés contiennent près de 5x plus de sucres",
        fontsize=11.5,
        fontweight="bold",
        loc="left",
        pad=14,
        color="#111111",
    )
    fig.subplots_adjust(bottom=0.22)
    return fig


def plot_paradoxe_produits_laitiers(df: pd.DataFrame) -> plt.Figure:
    """Graphique 5 : Nutri-Score median par sous-rayon laitier (illustration du paradoxe de Simpson)."""
    labels_sous_rayons = {
        "Cheese": "Fromages (sans sucre)",
        "Ice cream": "Glaces et crèmes glacées",
        "Dairy desserts": "Desserts lactés sucrés",
        "Milk and yogurt": "Laits et yaourts",
    }
    df_lait = df[df["pnns_groups_1"] == "Milk and dairy products"].copy()
    df_lait = df_lait[df_lait["pnns_groups_2"].isin(labels_sous_rayons.keys())]
    df_lait["sous_rayon_fr"] = df_lait["pnns_groups_2"].map(labels_sous_rayons)

    med_score = (
        df_lait.groupby("sous_rayon_fr")["nutriscore_score"]
        .median()
        .sort_values(ascending=True)
    )

    fig, ax = plt.subplots(figsize=(8.5, 4.0))
    couleurs = [
        COULEUR_ACCENT if "Fromages" in idx else COULEUR_PRIMAIRE
        for idx in med_score.index
    ]
    bars = ax.barh(med_score.index, med_score.values, color=couleurs, height=0.55)

    for bar in bars:
        w = bar.get_width()
        ax.text(
            w + 0.3,
            bar.get_y() + bar.get_height() / 2,
            f"Score {w:.0f}",
            va="center",
            ha="left",
            fontsize=9.5,
            fontweight="bold",
            color="#222222",
        )

    _styliser_axe(ax)
    ax.set_xlim(0, med_score.max() * 1.25)
    ax.set_xlabel(
        "Nutri-Score médian (plus le score est élevé, moins le produit est sain)",
        fontsize=9.5,
        color="#333333",
    )
    ax.set_title(
        "Produits laitiers : les fromages pénalisent le score sans contenir de sucre",
        fontsize=11.5,
        fontweight="bold",
        loc="left",
        pad=14,
        color="#111111",
    )
    fig.tight_layout()
    return fig


def plot_completude_top_marques(df: pd.DataFrame, top_n: int = 10) -> plt.Figure:
    """Graphique 6 : Taux de fiches completes sur les 7 nutriments cles pour les 10 plus grandes marques."""
    nutriments_cles = [
        "energy-kcal_100g",
        "fat_100g",
        "saturated-fat_100g",
        "carbohydrates_100g",
        "sugars_100g",
        "proteins_100g",
        "salt_100g",
    ]
    df_marques = df.dropna(subset=["brands"]).copy()
    top_marques = df_marques["brands"].value_counts().head(top_n).index
    df_top = df_marques[df_marques["brands"].isin(top_marques)].copy()
    df_top["est_complete"] = df_top[nutriments_cles].notna().all(axis=1)

    taux = (df_top.groupby("brands")["est_complete"].mean() * 100).sort_values(
        ascending=True
    )

    fig, ax = plt.subplots(figsize=(9, 4.5))
    couleurs = [COULEUR_ACCENT if v < 65 else COULEUR_PRIMAIRE for v in taux.values]
    bars = ax.barh(taux.index, taux.values, color=couleurs, height=0.6)

    ax.axvline(
        80, color="#2e7d32", linestyle="--", linewidth=1.2, label="Seuil cible (80 %)"
    )

    for bar in bars:
        w = bar.get_width()
        ax.text(
            w + 1.2,
            bar.get_y() + bar.get_height() / 2,
            f"{w:.1f}%",
            va="center",
            ha="left",
            fontsize=9,
            fontweight="bold",
            color="#222222",
        )

    _styliser_axe(ax)
    ax.set_xlim(0, 105)
    ax.set_xlabel("Part de fiches complètes (%)", fontsize=10, color="#333333")
    ax.set_title(
        "La complétude dépasse 92 % chez Nestlé et Casino mais chute sous 58 % chez Carrefour et Auchan",
        fontsize=10.5,
        fontweight="bold",
        loc="left",
        pad=14,
        color="#111111",
    )
    ax.legend(frameon=False, loc="lower right", fontsize=9)
    fig.tight_layout()
    return fig


def plot_controle_atwater(df: pd.DataFrame, echantillon: int = 4000) -> plt.Figure:
    """Graphique 7 : Controle physique Atwater (Energie declaree vs Energie calculee)."""
    fibres = df["fiber_100g"].fillna(0)
    e_calc = (
        9 * df["fat_100g"]
        + 4 * df["carbohydrates_100g"]
        + 4 * df["proteins_100g"]
        + 2 * fibres
    )
    masque = df["energy-kcal_100g"].notna() & e_calc.notna()

    df_sub = df.loc[masque, ["energy-kcal_100g"]].copy()
    df_sub["e_calc"] = e_calc.loc[masque]
    df_sample = df_sub.sample(n=min(echantillon, len(df_sub)), random_state=42)

    aberrant = (df_sample["energy-kcal_100g"] - df_sample["e_calc"]).abs() > 150

    fig, ax = plt.subplots(figsize=(6.5, 4.8))
    ax.scatter(
        df_sample.loc[~aberrant, "energy-kcal_100g"],
        df_sample.loc[~aberrant, "e_calc"],
        s=8,
        alpha=0.35,
        color=COULEUR_PRIMAIRE,
        label="Fiches cohérentes",
    )
    ax.scatter(
        df_sample.loc[aberrant, "energy-kcal_100g"],
        df_sample.loc[aberrant, "e_calc"],
        s=14,
        alpha=0.75,
        color=COULEUR_ACCENT,
        label="Anomalies (> 150 kcal d'écart)",
    )
    ax.plot(
        [0, 900],
        [0, 900],
        color="#111111",
        linestyle="--",
        linewidth=1.2,
        label="Égalité théorique",
    )

    _styliser_axe(ax)
    ax.set_xlim(0, 920)
    ax.set_ylim(0, 950)
    ax.set_xlabel(
        "Énergie déclarée sur l'étiquette (kcal / 100 g)", fontsize=9.5, color="#333333"
    )
    ax.set_ylabel(
        "Énergie calculée par formule Atwater (kcal / 100 g)",
        fontsize=9.5,
        color="#333333",
    )
    ax.set_title(
        "Plus de 4 100 fiches présentent une énergie incohérente à filtrer",
        fontsize=11,
        fontweight="bold",
        loc="left",
        pad=14,
        color="#111111",
    )
    ax.legend(frameon=False, loc="upper left", fontsize=8.5)
    fig.tight_layout()
    return fig
