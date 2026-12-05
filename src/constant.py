CSV_SELECTED_COLUMNS = [
    'code',
    'product_name',
    'brands',
    'quantity',
    'categories_tags',
    'main_category',
    'pnns_groups_1',
    'pnns_groups_2',
    'countries_tags',
    'labels_tags',
    'stores',
    'ingredients_text',
    'allergens',
    'additives_n',
    'nova_group',
    'nutriscore_score',
    'nutriscore_grade',
    'environmental_score_grade',
    'serving_size',
    'completeness',
    'created_t',
    'last_modified_t',
    'image_url'
]
FLAG_COLUMNS = [
    'product_name_manquant',
    'brands_manquant',
    'quantity_manquant',
    'categories_tags_manquant',
    'main_category_manquant',
    'ingredients_text_manquant',
    'allergens_manquant',
    'additives_n_manquant',
    'carbohydrates_100g_manquant',
    'fruits_vegetables_legumes_100g_manquant'
]
FINAL_SELECTED_COLUMNS = [
    'code',
    'product_name',
    'brands',
    'quantity',
    'labels_tags',
    'categories_tags',
    'main_category',
    'pnns_groups_1',
    'pnns_groups_2',
    'countries_tags',
    'ingredients_text',
    'allergens',
    'additives_n',
    'nova_group',
    'nutriscore_score',
    'nutriscore_grade',
    'environmental_score_grade',
    'completeness',
    'created_t',
    'last_modified_t',
    'image_url'
]
CSV_SELECTED_NUTRIMENT_COLUMNS = [
    'energy-kcal_100g',
    'energy_100g',
    'fat_100g',
    'saturated-fat_100g',
    'carbohydrates_100g',
    'sugars_100g',
    'fiber_100g',
    'proteins_100g',
    'salt_100g',
    'sodium_100g',
    'fruits-vegetables-legumes_100g'
]
CSV_SELECTED_CATEGORIES = [
    'Sugary snacks',
    'Fish Meat Eggs',
    'Cereals and potatoes',
    'Milk and dairy products',
    'Beverages',
    # 'Fat and sauces',
    # 'Composite foods',
    # 'Fruits and vegetables',
    # 'Salty snacks'
]
TEXT_TYPE = [
    'code',
    'product_name',
    'brands',
    'quantity',
    'labels_tags',
    'categories_tags',
    'main_category',
    'pnns_groups_1',
    'pnns_groups_2',
    'countries_tags',
    'labels_tags',
    'stores',
    'ingredients_text',
    'allergens',
    'nutriscore_grade',
    'environmental_score_grade',
    'serving_size',
    'image_url'
]
NUMERIC_TYPE = [
    "additives_n",
    "nova_group",
    "nutriscore_score",
    "completeness"
]
DATETIME_TYPE = [
    'created_t',
    'last_modified_t'
]
STRATEGIE_PAR_DEFAUT = {
    # --- Identification et affichage ---
    "product_name": "drapeau",       # MCAR-proche (2.3% manquants) : essentiel a l'affichage, le drapeau signale l'anomalie
    "brands": "drapeau",             # MAR (24.9% manquants) : impossible a deviner statistiquement, conserve pour l'affichage
    "quantity": "drapeau",           # MNAR (44.7% manquants) : souvent absent sur produits bruts, conserve avec drapeau
    "categories_tags": "drapeau",    # MAR (0% brut) : sert a deriver main_category, drapeau si absent
    "main_category": "drapeau",      # MAR : derivee du dernier tag de categories_tags si vide, drapeau cree avant derivation
    "labels_tags": "drapeau",        # MNAR/MAR (44.5% manquants) : conserve pour les filtres et l'assistant

    # --- Colonnes bruit / hors perimetre (supprimees) ---
    "stores": "supprimer_colonne",       # MNAR (70.8% manquants) : donnee declarative volatile, inutile au modele
    "serving_size": "supprimer_colonne", # MCAR-proche (80.4% manquants) : texte trop heterogene, calculs faits pour 100g

    # --- Texte libre et securite sanitaire ---
    "ingredients_text": "drapeau",   # MAR (48.0% manquants) : texte unique non imputable, drapeau pour l'assistant IA
    "allergens": "drapeau",          # MNAR (76.5% manquants) : ne jamais imputer pour des raisons de securite alimentaire

    # --- Colonnes derivees par Open Food Facts ---
    "additives_n": "garder",         # Derivee d'ingredients_text (48.0% manquants) : inutile d'ajouter un drapeau redondant
    "nova_group": "garder",          # Derivee/MAR (49.3% manquants) : imputation statistique (mode) reservee apres le split ML
    "nutriscore_score": "garder",    # Cible/Derivee (20.1% manquants) : ne jamais imputer la cible avant evaluation

    # --- Nutriments cles (imputation metier deterministe faite en amont, statistique apres split) ---
    "energy-kcal_100g": "garder",    # MAR (15.8% manquants) : derivee de energy_100g / 4/4/9, mediane rayon apres split ML
    "energy_100g": "garder",         # MAR (15.7% manquants) : realignee sur energy-kcal_100g * 4.184 en nettoyage
    "fat_100g": "garder",            # MAR/MNAR (16.1% manquants) : imputation statistique (mediane rayon) apres split ML
    "saturated-fat_100g": "garder",  # MAR/MNAR (16.7% manquants) : imputation statistique (mediane rayon) apres split ML
    "carbohydrates_100g": "garder",  # MAR/MNAR (16.2% manquants) : imputation statistique (mediane rayon) apres split ML
    "sugars_100g": "garder",         # MAR (16.5% manquants) : imputation statistique (mediane rayon) apres split ML
    "proteins_100g": "garder",       # MAR/MNAR (16.1% manquants) : imputation statistique (mediane rayon) apres split ML
    "salt_100g": "garder",           # MAR (18.5% manquants) : derivee de sodium_100g * 2.5, mediane rayon apres split ML
    "sodium_100g": "garder",         # MAR (18.5% manquants) : derivee de salt_100g / 2.5 (ecartee en ML pour colinearite)

    # --- Nutriments tres lacunaires (MNAR : absence informative) ---
    "fiber_100g": "drapeau",                       # MNAR (57.5% manquants) : non obligatoire sur etiquettes (ex: viandes), drapeau utile au ML
    "fruits-vegetables-legumes_100g": "drapeau",   # MNAR (50.2% manquants) : absent sur produits sans fruits/legumes, drapeau utile au ML
}
FLAG_COLUMNS = [f"{col}_manquant" for col, dec in STRATEGIE_PAR_DEFAUT.items() if dec == "drapeau"]
