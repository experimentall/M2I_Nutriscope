# Définition du Périmètre — Projet NutriScope

## 1. Contexte et objectif du périmètre

NutriScope accompagne les consommateurs lors de leurs courses alimentaires en magasin :
1. En analysant la qualité nutritionnelle d'un produit scanné via son code-barres.
2. En proposant des alternatives plus saines et comparables au sein du même rayon.

Face à la volumétrie brute du dump CSV Open Food Facts (~12,15 Go décompressé, 211 colonnes, 4 532 767 lignes), l'objectif de ce document est de formaliser un **périmètre cohérent, nettoyé et exploitable**, aligné sur les contraintes fonctionnelles de l'application et du moteur de recommandation.

---

## 2. Périmètre géographique et volumétrie globale

Le périmètre cible est restreint au **marché français** via le filtre sur le tag standardisé :
`countries_tags` contenant `'en:france'`.

### Résultats du profiling (Périmètre France — source CSV) :
* **Nombre total de fiches produits France :** ~1 261 274 références (27,83 % du catalogue mondial).
* **Collisions de codes-barres (doublons) :** ~60 doublons supprimés sur la clé primaire `code`.
* **Part des produits avec Nutri-Score officiel exploitable (grades A à E) :** ~37 % des fiches françaises (le reste étant `unknown`, `not-applicable` ou manquant).

---

## 3. Critères de sélection des données et seuil de complétude

### A. Règles d'audit et de filtrage qualité
Lors du profiling, plusieurs anomalies liées à la saisie collaborative ont été identifiées et seront filtrées lors du nettoyage :
* **Doublons :** Conservation de la première occurrence unique par `code` (format texte `str` pour préserver les zéros initiaux EAN-13).
* **Valeurs physiquement impossibles :** Exclusion des lignes présentant des nutriments négatifs (`< 0 g`) ou supérieurs à `100 g` pour 100 g de produit (`sugars_100g`, `salt_100g`, `fat_100g`, `proteins_100g`, `carbohydrates_100g`), ainsi que les énergies aberrantes (`energy-kcal_100g > 900 kcal`).
* **Incohérences nutritionnelles :** Exclusion des produits où `sugars_100g > carbohydrates_100g` ou `saturated-fat_100g > fat_100g`.

### B. Seuil de complétude minimal par produit retenu
Pour intégrer la base applicative NutriScope (API et moteur de substitution), un produit doit respecter les **4 conditions cumulatives suivantes** :
1. Posséder un `code` et un `product_name` non vides.
2. Appartenir à l'un des **5 rayons majeurs** retenus (`pnns_groups_1`).
3. Disposer d'un `nutriscore_grade` valide (`a`, `b`, `c`, `d` ou `e`).
4. Avoir au moins **80 % des nutriments clés renseignés** (énergie, lipides, acides gras saturés, sucres, protéines, sel) afin de permettre le calcul de similarité pour la substitution.

---

## 4. Inventaire des colonnes : retenues vs écartées

Sur les 211 colonnes du fichier CSV source (référencées dans `data-fields.txt`), **22 colonnes** sont conservées pour couvrir l'ensemble des besoins fonctionnels :

### Colonnes conservées (22 colonnes)

| Colonne CSV | Type | Complétude France | Usage fonctionnel NutriScope |
| :--- | :--- | :---: | :--- |
| `code` | `string` | 100 % | Identifiant unique du produit (scan / recherche). |
| `countries_tags` | `string` | 100 % | Filtre géographique (`en:france`). |
| `product_name` | `string` | ~93 % | Affichage du nom commercial du produit. |
| `brands` | `string` | ~56 % | Affichage de la marque (conservée malgré les manquants car essentielle à l'affichage). |
| `brands_tags` | `string` | ~56 % | Version normalisée de la marque pour les filtres. |
| `quantity` | `string` | ~45 % | Affichage du conditionnement (ex. « 500 g »). |
| `pnns_groups_1` | `string` | ~65 % | Macro-rayon officiel utilisé pour segmenter les 5 univers du catalogue. |
| `categories_tags` | `string` | ~53 % | Sous-catégories normalisées pour affiner la substitution intra-rayon. |
| `nutriscore_grade` | `string` | ~98 % *(~37 % A-E)* | Affichage de la note officielle (A à E). |
| `nutriscore_score` | `float` | ~37 % | Score numérique brut (-15 à +40) pour classer les alternatives. |
| `nova_group` | `float` | ~27 % | Indicateur complémentaire d'ultra-transformation (1 à 4). |
| `energy-kj_100g` | `float` | ~50 % | Valeur énergétique en kJ (calcul Nutri-Score). |
| `energy-kcal_100g` | `float` | ~50 % | Valeur énergétique en kcal (affichage utilisateur). |
| `fat_100g` | `float` | ~50 % | Teneur en matières grasses / lipides (g). |
| `saturated-fat_100g` | `float` | ~50 % | Teneur en acides gras saturés (g). |
| `carbohydrates_100g` | `float` | ~50 % | Teneur en glucides (g). |
| `sugars_100g` | `float` | ~50 % | Teneur en sucres (g). |
| `fiber_100g` | `float` | ~25 % | Teneur en fibres (g). |
| `proteins_100g` | `float` | ~50 % | Teneur en protéines (g). |
| `salt_100g` | `float` | ~45 % | Teneur en sel (g). |
| `ingredients_text` | `string` | ~29 % | Liste des ingrédients pour l'assistant IA. |
| `allergens_tags` | `string` | ~98 % | Alertes allergènes sur la fiche produit. |
| `image_url` / `image_small_url` | `string` | ~95 % | Affichage des visuels produits dans l'interface. |

### Colonnes explicitement écartées et justifications (189 colonnes)

| Famille de colonnes | Exemple(s) | Justification de l'exclusion |
| :--- | :--- | :--- |
| **Métadonnées collaboratives** | `creator`, `editors`, `last_modified_by`, `states_tags`, `rev` | Bruit technique interne à Open Food Facts, sans valeur pour le consommateur. |
| **Scores environnementaux** | `environmental_score_grade`, `environmental_score_data` | Hors périmètre fonctionnel (centré sur la nutrition et le Nutri-Score). |
| **Emballages & traçabilité** | `packaging`, `packaging_tags`, `emb_codes`, `origins` | Taux de valeurs manquantes supérieur à 70 % et non requis pour le MVP. |
| **Micronutriments rares** | `butyric-acid_100g`, `taurine_100g`, `silica_100g`, `biotin_100g` | Plus de 130 colonnes avec > 99 % de valeurs manquantes (variance quasi nulle). |
| **Doublons linguistiques** | `labels_en`, `countries_en`, `allergens_en` | Redondants avec les colonnes `*_tags` déjà normalisées. |

---

## 5. Périmètre métier : les 5 rayons couverts au lancement

La segmentation du catalogue s'appuie sur la nomenclature officielle **`pnns_groups_1`**. Sur les 11 groupes existants, **5 catégories majeures** sont retenues pour le lancement de NutriScope :

### 1. Sugary snacks (~293 564 produits)
* **Justification :** Catégorie la plus volumineuse du catalogue (biscuits, chocolats, confiseries). Caractérisée par une forte densité énergétique et sucrée (majorité de Nutri-Score D et E), elle offre le plus fort potentiel d'amélioration nutritionnelle via la recommandation d'alternatives.

### 2. Fish Meat Eggs (~195 033 produits)
* **Justification :** Pilier des apports protéiques du catalogue. Son profil nutritionnel (richesse en protéines, absence quasi totale de glucides et fibres) est structurellement distinct des autres rayons.

### 3. Cereals and potatoes (~184 408 produits)
* **Justification :** Base énergétique salée (pâtes, riz, pains, féculents). Les écarts de Nutri-Score y sont très marqués selon le raffinage et l'ajout de sel ou de matières grasses, ce qui rend la substitution intra-rayon particulièrement pertinente.

### 4. Milk and dairy products (~176 355 produits)
* **Justification :** Univers laitier homogène couvrant l'intégralité du spectre Nutri-Score (du lait écrémé A aux fromages affinés E), idéal pour proposer des équivalents moins gras ou moins salés.

### 5. Beverages (~150 856 produits)
* **Justification :** Les boissons sans alcool doivent impérativement être isolées dans un rayon dédié car l'algorithme officiel du Nutri-Score applique des seuils spécifiques aux liquides (beaucoup plus stricts sur les sucres et les calories que pour les aliments solides).

### Justification des 6 groupes écartés au lancement
* **Salty snacks (~75 497) :** Volume plus restreint ; produits apéritifs souvent redondants avec les biscuits salés/féculents.
* **Composite foods (~104 101) :** Plats préparés (pizzas, sandwichs, lasagnes) aux recettes trop hétérogènes pour garantir des substitutions cohérentes dans un premier modèle.
* **Fat and sauces (~125 905) :** Profil nutritionnel extrême (proche de 100 % de lipides) agissant comme valeur aberrante (*outlier*) lors du calcul des distances entre produits.
* **Fruits and vegetables (~100 741) :** Quasi-totalité des produits classés A ; faible intérêt d'un moteur de substitution sur des produits bruts.
* **Alcoholic beverages (~37 559) :** Non concernés par le calcul du Nutri-Score.
* **Baby foods (~4 697) :** Volume trop faible et réglementation nutritionnelle spécifique à la petite enfance.

---

## 6. Mentions légales et crédits

* Les données nutritionnelles et textuelles sont issues d'**Open Food Facts** et exploitées sous licence **ODbL** (*Open Database License*).
* Les visuels produits sont hébergés via Open Food Facts sous licence **CC-BY-SA 3.0**.
