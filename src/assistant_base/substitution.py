import math
from pathlib import Path

import numpy as np
import pandas as pd

NUTRIENT_COLS = ["kcal", "lipides", "satures", "sucres", "sel", "fibres", "proteines"]
RENOMMAGE = {
    "code": "code", "product_name": "nom", "brands": "marque", "nutriscore_grade": "nutriscore",
    "energy-kcal_100g": "kcal", "fat_100g": "lipides",
    "saturated-fat_100g": "satures", "sugars_100g": "sucres",
    "salt_100g": "sel", "fiber_100g": "fibres", "proteins_100g": "proteines",
}
RAYONS_FR: dict[str, str] = {
    "sugary-snacks": "Snacks sucrés",
    "fish-meat-eggs": "Viandes, poissons et œufs",
    "milk-and-dairy-products": "Produits laitiers",
    "cereals-and-potatoes": "Céréales et féculents",
    "beverages": "Boissons",
}
ETIQUETTES_BIO = {"en:organic", "fr:ab-agriculture-biologique", "en:eu-organic"}
MAX_DISTANCE = 3.95  # Seuil optimal calibré au 90e percentile, élimine les candidats situés à plus de 3,95 écarts-types

def en_liste(valeur):
    """Convertit une cellule d'étiquettes (liste, tableau ou texte « a,b ») en liste."""
    if valeur is None or (isinstance(valeur, float) and np.isnan(valeur)):
        return []
    if isinstance(valeur, str):
        return [t.strip() for t in valeur.split(",") if t.strip()]
    return list(valeur)

def preparation_donnee(source_parquet):
    source = Path(source_parquet)
    catalogue = pd.read_parquet(source).rename(columns=RENOMMAGE)

    if "bio" not in catalogue.columns and "labels_tags" in catalogue.columns:
        catalogue["bio"] = catalogue["labels_tags"].apply(
            lambda v: bool(ETIQUETTES_BIO & set(en_liste(v))))
    if "sous_categorie" not in catalogue.columns and "categories_tags" in catalogue.columns:
        catalogue["sous_categorie"] = catalogue["categories_tags"].apply(
            lambda v: (en_liste(v) or [None])[-1])
        
    if "rayon" in catalogue.columns:
        catalogue["rayon"] = (
            catalogue["rayon"]
            .astype("string")
            .str.strip()
            .str.lower()
            .replace(RAYONS_FR)
        )

    # Nutri-Score en majuscules ; toute valeur hors A-E devient « manquante »
    catalogue["nutriscore"] = catalogue["nutriscore"].astype(str).str.strip().str.upper()
    catalogue.loc[~catalogue["nutriscore"].isin(list("ABCDE")), "nutriscore"] = np.nan
    catalogue["bio"] = catalogue["bio"].fillna(False).astype(bool)

    # Remplacement des nutriments manquants par médiane par sous-catégorie, puis médiane globale en dernier recours
    for col in NUTRIENT_COLS:
        # Calcul de la médiane par sous-catégorie et alignement sur la structure du catalogue
        mediane_sous_cat = catalogue.groupby("sous_categorie")[col].transform("median")
        
        # Remplacement des manquants par la médiane de la sous-catégorie
        catalogue[col] = catalogue[col].fillna(mediane_sous_cat)
        
        # En dernier recours, imputation des sous-catégories vides par la médiane globale de la colonne
        mediane_globale = catalogue[col].median()
        catalogue[col] = catalogue[col].fillna(mediane_globale)

    # masque_impossible, filtrer le catalogue
    masque_impossible = None
    somme_nutriments = (
        catalogue["lipides"].fillna(0)
        + catalogue["sucres"].fillna(0)
        + catalogue["proteines"].fillna(0)
        + catalogue["fibres"].fillna(0)
    )
    condition_somme_trop_haute = somme_nutriments > 100
    condition_kcal_trop_haute = catalogue["kcal"] > 900
    masque_impossible = condition_somme_trop_haute | condition_kcal_trop_haute
    catalogue = catalogue.loc[~masque_impossible].reset_index(drop=True)

    return catalogue

# La dispersion moyenne de chacun des nutriments
# Normaliser les nutriments pour calculer une distance équitable
def compute_scales(enregistrements):
    """
    Calcule l'écart-type de chaque nutriment sur l'ensemble des produits complets.
    Sert de facteur d'échelle pour normaliser la distance euclidienne.
    """
    # Filtrage initial pour ne garder que les lignes sans aucun NaN ou None
    complets = []
    for p in enregistrements:
        est_complet = True
        for col in NUTRIENT_COLS:
            val = p.get(col)
            if val is None or (isinstance(val, float) and math.isnan(val)):
                est_complet = False
                break
        if est_complet:
            complets.append(p)
            
    if not complets:
        return {col: 1.0 for col in NUTRIENT_COLS}
        
    n = len(complets)
    scales = {}
    
    for col in NUTRIENT_COLS:
        valeurs = [p[col] for p in complets]
        moyenne = sum(valeurs) / n
        variance = sum((v - moyenne) ** 2 for v in valeurs) / n
        ecart_type = math.sqrt(variance)
        # Sécurité anti-division par zéro
        scales[col] = ecart_type if ecart_type > 0 else 1.0
        
    return scales

def filter_candidates(produit_scanne, enregistrements):
    """
    Règles de garde de NutriScope : extrait les candidats comparables.
    Filtre : même rayon, même sous-catégorie, données complètes, et exclut le produit scanné.
    """
    candidats = []
    ref_code = produit_scanne.get("code")
    ref_rayon = produit_scanne.get("rayon")
    ref_subcat = produit_scanne.get("sous_categorie")
    
    for p in enregistrements:
        # Écarter le produit d'origine
        if p.get("code") == ref_code:
            continue
        # Même rayon et même sous-catégorie (garantie du même usage culinaire)
        if p.get("rayon") != ref_rayon or p.get("sous_categorie") != ref_subcat:
            continue
            
        # Vérification de l'intégralité des nutriments obligatoires
        est_complet = True
        for col in NUTRIENT_COLS:
            val = p.get(col)
            if val is None or (isinstance(val, float) and math.isnan(val)):
                est_complet = False
                break
        if not est_complet:
            continue
            
        candidats.append(p)
        
    return candidats

def rank_candidates(produit_scanne, candidats, scales, prefer_bio=False):
    """
    Classe les candidats selon l'ordre de priorité métier :
    1. Respect du label bio (si demandé et si le produit d'origine est bio)
    2. Meilleur Nutri-Score (A d'abord, E en dernier)
    3. Distance nutritionnelle la plus faible (le plus proche voisin)
    """
    ref_bio = produit_scanne.get("bio", False)
    mapping_nutri = {"A": 0, "B": 1, "C": 2, "D": 3, "E": 4}
    
    def cle_tri(cand):
        # Gestion du critère BIO (Pénalité de 1 si non-bio face à une référence bio)
        critere_bio = 0
        if prefer_bio and ref_bio:
            critere_bio = 0 if cand.get("bio", False) else 1
                
        # Remplacement du Nutri-Score par son rang numérique
        grade = str(cand.get("nutriscore", "")).strip().upper()
        rang_nutri = mapping_nutri.get(grade, 99)
        
        # Distance euclidienne normalisée par l'écart-type
        somme_carres = 0.0
        for col in NUTRIENT_COLS:
            diff = produit_scanne[col] - cand[col]
            somme_carres += (diff / scales[col]) ** 2
        dist = math.sqrt(somme_carres)
        
        return (critere_bio, rang_nutri, dist)
        
    # Tri stable de Python basé sur le tuple de priorités
    candidats_tries = sorted(candidats, key=cle_tri)
    
    # Injection de la distance finale calculée dans l'objet pour l'affichage final
    for c in candidats_tries:
        somme_carres = 0.0
        for col in NUTRIENT_COLS:
            diff = produit_scanne[col] - c[col]
            somme_carres += (diff / scales[col]) ** 2
        c["distance"] = math.sqrt(somme_carres)
        
    return candidats_tries

def filtrer_sucres(code, suggestions, enregistrements, tolerance=0.10):
    """
    Écarte les suggestions plus sucrées que le produit d'origine (+ tolérance).
    """
    index_base = {p["code"]: p for p in enregistrements}
    prod_origine = index_base.get(code)
    if not prod_origine:
        return suggestions
        
    sucres_origine = prod_origine.get("sucres", 0.0)
    if sucres_origine is None or (isinstance(sucres_origine, float) and math.isnan(sucres_origine)):
        sucres_origine = 0.0
        
    seuil_maximal = sucres_origine * (1.0 + tolerance)
    
    suggestions_filtrees = []
    for s in suggestions:
        sucres_cand = s.get("sucres", 0.0)
        if sucres_cand is None or (isinstance(sucres_cand, float) and math.isnan(sucres_cand)):
            sucres_cand = 0.0
            
        # On conserve uniquement si la teneur en sucre respecte la tolérance
        if sucres_cand <= seuil_maximal:
            suggestions_filtrees.append(s)
            
    return suggestions_filtrees

def suggest_substitutes(code_produit, enregistrements, k=3, max_distance=MAX_DISTANCE, scales=None):
    """
    Trouve le produit, filtre ses candidats, conserve uniquement ceux qui AMÉLIORENT 
    le Nutri-Score et respectent la distance maximale, applique le filtre sur les sucres, 
    puis retourne les k meilleurs.
    """
    # Trouver le produit scanné d'origine
    produit_scanne = next((p for p in enregistrements if p.get("code") == code_produit), None)
    if not produit_scanne:
        return []
        
    # Vérification que le produit scanné possède ses nutriments
    for col in NUTRIENT_COLS:
        val = produit_scanne.get(col)
        if val is None or (isinstance(val, float) and math.isnan(val)):
            return []
            
    if scales is None:
        scales = compute_scales(enregistrements)
        
    # Extraire et classer l'ensemble des candidats valides
    candidats = filter_candidates(produit_scanne, enregistrements)
    candidats_classes = rank_candidates(produit_scanne, candidats, scales, prefer_bio=produit_scanne.get("bio", False))
    
    mapping_nutri = {"A": 0, "B": 1, "C": 2, "D": 3, "E": 4}
    grade_ref = str(produit_scanne.get("nutriscore", "")).strip().upper()
    rang_reference = mapping_nutri.get(grade_ref, 99)
    
    suggestions_initiales = []
    
    # Application des filtres de garde de base (Nutri-Score et distance maximale)
    for c in candidats_classes:
        # Exclure si le Nutri-Score n'est pas STRICTEMENT meilleur
        grade_cand = str(c.get("nutriscore", "")).strip().upper()
        if mapping_nutri.get(grade_cand, 99) >= rang_reference:
            continue
            
        # Exclure si le candidat dépasse la barrière de similarité maximale
        if c.get("distance", 0.0) > max_distance:
            continue
            
        suggestions_initiales.append(c)
        
    # Application de la règle métier sur les sucres
    # On passe la liste de toutes les suggestions valides au filtre
    suggestions_valides = filtrer_sucres(code_produit, suggestions_initiales, enregistrements, tolerance=0.10)
        
    # On retourne uniquement les k premiers résultats après filtrage complet
    return suggestions_valides[:k]
