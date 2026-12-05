# Stratégie de Traitement des Données Manquantes — NutriScope

Ce document détaille les choix méthodologiques pour la gestion des données manquantes du projet NutriScope (source : `openfoodfacts.fr.csv`, 386 465 produits sur les 5 rayons du périmètre France). L'objectif est de préparer un jeu de données fiable tout en évitant toute fuite de données (*data leakage*) avant la modélisation.

---

## 1. Diagnostic des Mécanismes de Manquants (MCAR / MAR / MNAR)

L'audit réalisé sur les 34 colonnes du périmètre met en évidence trois mécanismes distincts :

1. **MAR (Missing At Random — lié à la qualité de saisie de la fiche) :**
   * Lorsque `ingredients_text` est absent (48,0 % des fiches), le taux de manquants des nutriments clés passe de **~7 % à ~26 %** (facteur ×3,8), et celui de `quantity` passe de **19,9 % à 71,7 %**.
   * La médiane de `completeness` chute de **0,675** quand un nutriment est présent à **0,450** quand il est absent.
2. **MNAR (Missing Not At Random — lié à la valeur elle-même ou à la réglementation) :**
   * `fiber_100g` manque à **57,5 %** au global, mais atteint **70,0 %** dans *Fish Meat Eggs* (viandes, poissons, oeufs ne contiennent pas de fibres ; mention non obligatoire sur l'étiquette).
   * `fruits-vegetables-legumes_100g` manque à **50,2 %** (100 % absent lorsque la liste d'ingrédients n'est pas renseignée).
   * `allergens` manque à **76,5 %** (93,0 % dans les boissons) : la case reste vide lorsqu'aucun allergène majeur n'est déclaré.
3. **Colonnes dérivées par Open Food Facts :**
   * `additives_n` (0,0 % manquant si ingrédients présents vs 100 % si absents), `nova_group` (49,3 % manquant) et `nutriscore_score` (20,1 % manquant) sont calculés automatiquement par Open Food Facts à partir des ingrédients et nutriments.

---

## 2. Dictionnaire Complet des Stratégies (`STRATEGIE_PAR_DEFAUT`)

| Colonne | Usage dans NutriScope | Taux de manquants | Mécanisme | Décision | Justification Métier / Technique |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `nutriscore_grade` | Cible principale du modèle ML | 0,0 % *(avant `unknown`)* | Dérivée / MAR | `garder` | **Ne jamais imputer la cible.** Les valeurs sentinelles `unknown` et `not-applicable` sont normalisées en `NA` dans `normaliser_textes`. |
| `nutriscore_score` | Cible numérique / Classement | 20,1 % | Dérivée / MAR | `garder` | Variable cible potentielle. Les valeurs manquantes sont conservées intactes. |
| `energy-kcal_100g` | Feature nutritionnelle clé | 15,8 % | MAR | `imputation métier` puis `imputation statistique après split (médiane rayon)` | Dérivation exacte via `energy_100g / 4.184` ou recalcul `4/4/9` au nettoyage. Le reliquat sera imputé par médiane du rayon après le split. |
| `energy_100g` | Feature nutritionnelle / Vérification | 15,7 % | MAR | `imputation métier` puis `garder` | Réalignée sur `energy-kcal_100g * 4.184` après nettoyage et contrôle de cohérence. |
| `salt_100g` | Composante Nutri-Score | 18,5 % | MAR | `imputation métier` puis `imputation statistique après split (médiane rayon)` | Dérivation exacte depuis `sodium_100g * 2.5` au nettoyage. Le reliquat sera imputé par médiane du rayon après le split. |
| `sodium_100g` | Feature nutritionnelle / Contrôle | 18,5 % | MAR | `imputation métier` puis `garder` | Dérivé depuis `salt_100g / 2.5` (sera écarté des features ML pour colinéarité à 0,999 avec le sel). |
| `fat_100g` | Macronutriment / Substitution | 16,1 % | MAR / MNAR | `imputation statistique après split (médiane rayon)` | Valeur macro-économique essentielle, taux de manquants modéré et homogène entre rayons (12,1 % à 20,8 %). |
| `saturated-fat_100g` | Composante Nutri-Score | 16,7 % | MAR / MNAR | `imputation statistique après split (médiane rayon)` | Donnée critique pour le calcul des points négatifs du Nutri-Score. |
| `sugars_100g` | Composante Nutri-Score | 16,5 % | MAR | `imputation statistique après split (médiane rayon)` | Déclaration obligatoire sur l'étiquette ; imputation par médiane du rayon après le split. |
| `proteins_100g` | Composante Nutri-Score | 16,1 % | MAR / MNAR | `imputation statistique après split (médiane rayon)` | Composante des points positifs du Nutri-Score. |
| `carbohydrates_100g` | Macronutriment / Contrôle Atwater | 16,2 % | MAR / MNAR | `garder + drapeau` | Conservé pour le contrôle énergétique `4/4/9` avec drapeau pour signaler l'absence au modèle. |
| `fiber_100g` | Composante Nutri-Score (points P) | 57,5 % | MNAR | `garder + drapeau` | **> 10 % de manquants (MNAR).** Non obligatoire sur l'étiquette dans plusieurs pays ; le drapeau `fiber_100g_manquant` préserve l'information d'absence. |
| `fruits-vegetables-legumes_100g` | Composante Nutri-Score (points P) | 50,2 % | MNAR | `garder + drapeau` | **> 10 % de manquants (MNAR).** Rarement renseigné sur les produits transformés ; le drapeau `fruits_vegetables_legumes_100g_manquant` signale la non-déclaration. |
| `nova_group` | Indicateur d'ultra-transformation | 49,3 % | Dérivée / MAR | `imputation statistique après split (mode rayon)` | Calculé par Open Food Facts à partir des ingrédients. Imputé post-split par le mode du rayon. |
| `additives_n` | Compteur d'additifs / Score | 48,0 % | Dérivée / MAR | `garder + drapeau` | Dérivé d'`ingredients_text` (0 % manquant si ingrédients présents, 100 % si absents). |
| `product_name` | Affichage / Identification | 2,3 % | MCAR-proche | `garder + drapeau` | Identification essentielle, le manque est suspect. Le drapeau `product_name_manquant` isole l'anomalie. |
| `brands` | Assistant / Affichage / Filtres | 24,9 % | MAR | `garder + drapeau` | Impossible à deviner statistiquement. Le drapeau `brands_manquant` isole les produits sans marque. |
| `quantity` | Affichage portion / Fiche | 44,7 % | MNAR | `garder + drapeau` | Souvent omis sur les produits bruts ou formats spécifiques ; conservé avec drapeau pour l'affichage. |
| `categories_tags` | Regroupement / Alignement | 0,0 % *(brut)* | MAR / MNAR | `garder + drapeau` | Sert à dériver `main_category`. Ligne supprimée si `main_category` ET `categories_tags` sont manquants. |
| `main_category` | Classification fine produit | 0,0 % *(brut)* | MAR | `garder + drapeau` | Dérivée du dernier tag de `categories_tags` si vide, avec création du drapeau `main_categorie_manquant`. |
| `labels_tags` | Filtres (Bio, Vegan, Sans Gluten) | 44,5 % | MNAR / MAR | `garder + drapeau` | Conservé avec drapeau pour les filtres de recherche et l'assistant (TP 16). |
| `ingredients_text` | Assistant conversationnel | 48,0 % | MAR | `garder + drapeau` | Texte libre unique non imputable. Le drapeau `ingredients_text_manquant` indique à l'assistant l'absence de liste. |
| `allergens` | Sécurité / Alertes allergènes | 76,5 % | MNAR | `garder + drapeau` | Ne jamais imputer pour des raisons de sécurité alimentaire. Le drapeau signale l'absence de déclaration. |
| `serving_size` | Affichage de la portion | 80,4 % | MCAR-proche | `garder` | Syntaxe textuelle trop hétérogène (ex. « 1 pot », « 2 biscuits ») ; tous les calculs NutriScope sont ramenés à 100 g. |
| `stores` | Affichage cartographique | 70,8 % | MNAR | `supprimer la colonne` | Information déclarative volatile, non requise pour le moteur nutritionnel ni l'assistant. |
| **Produit sans aucun nutriment clé** | Ligne inutilisable | — | — | `supprimer la ligne` | Suppression systématique des lignes dont les 11 colonnes nutritionnelles sont toutes `NA`, ainsi que des fiches avec `completeness < 0.25`. |

---

## 3. Point de Contrôle 3 : Justification Détaillée des Variables > 10 % de Manquants

Chaque variable dépassant le seuil critique de 10 % de valeurs manquantes fait l'objet d'une décision justifiée par son usage dans NutriScope :

1. **`fiber_100g` (57,5 % de manquants — MNAR) :**
   * *Usage :* Calcul des points positifs du Nutri-Score.
   * *Justification :* La mention des fibres n'est pas obligatoire sur l'étiquetage européen (règlement INCO) sauf allégation nutritionnelle ; elle est donc absente à 70,0 % dans les viandes/poissons. Une imputation par la médiane fausserait le profil des produits carnés. Décision : **`garder + drapeau`** (`fiber_100g_manquant`).
2. **`fruits-vegetables-legumes_100g` (50,2 % de manquants — MNAR) :**
   * *Usage :* Composante des points positifs du Nutri-Score.
   * *Justification :* Rarement indiqué explicitement sur l'emballage des produits transformés. Le drapeau permet au modèle de distinguer l'absence de déclaration d'une teneur nulle mesurée. Décision : **`garder + drapeau`**.
3. **`energy-kcal_100g`, `fat_100g`, `saturated-fat_100g`, `sugars_100g`, `proteins_100g`, `salt_100g` (15,8 % à 18,5 % de manquants — MAR) :**
   * *Usage :* Features principales du modèle prédictif et calcul de similarité pour la substitution.
   * *Justification :* Le taux de manquants est modéré et directement lié à la complétude générale de la fiche (`completeness` chute de 0,675 à ~0,450). Après dérivation déterministe (`kJ -> kcal` et `sodium -> sel`), le reliquat est conservé pour être imputé par **médiane du rayon après le split train/test**.
4. **`carbohydrates_100g` (16,2 % de manquants — MAR / MNAR) :**
   * *Usage :* Contrôle énergétique Atwater (`4/4/9`) et cohérence avec `sugars_100g`.
   * *Justification :* Conservé avec drapeau (`carbohydrates_100g_manquant`) pour signaler les fiches dont le contrôle calorique est partiel.
5. **`brands` (24,9 %), `quantity` (44,7 %), `labels_tags` (44,5 %), `ingredients_text` (48,0 %), `allergens` (76,5 %) :**
   * *Usage :* Affichage sur les fiches produits, filtres et assistant conversationnel.
   * *Justification :* Données textuelles ou réglementaires propres à chaque produit qu'il est impossible ou dangereux (allergènes) d'estimer statistiquement. Décision : **`garder + drapeau`**.
6. **`nova_group` (49,3 %) et `additives_n` (48,0 %) :**
   * *Usage :* Indicateurs complémentaires d'ultra-transformation.
