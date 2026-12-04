# Journal de bord — Projet NutriScope (Open Food Facts)

## TP 1 — Démarrage & Exploration initiale

---

### 1. Architecture du dépôt Git & Outillage
Le dépôt a été initialisé selon l'arborescence imposée :
* `data/` : stockage local des données brutes et nettoyées (**exclu du versioning Git** via `.gitignore` en raison du poids des fichiers).
* `notebooks/` : notebooks d'exploration et d'analyse (`010_exploration_csv.ipynb`, `011_exploration_parquet.ipynb`).
* `src/` : scripts Python réutilisables (téléchargement, nettoyage, API).
* `docs/` : documentation du projet et journal de bord (`journal.md`).

> **Licence des données :** Les données proviennent de la base collaborative *Open Food Facts*, mise à disposition sous licence **ODbL** (*Open Database License*). Toute réutilisation publique doit mentionner la source Open Food Facts.

---

### 2. Choix de la source de données et stratégie de téléchargement
Sur `world.openfoodfacts.org/data`, plusieurs formats d'exports complets sont proposés :
1. **MongoDB dump** (`.gz`) : nécessite une instance MongoDB locale.
2. **JSONL** (`.jsonl.gz`) : structure imbriquée, plus complexe à parser directement en tableau plat.
3. **Parquet** (hébergé sur Hugging Face) : très performant et léger (~7,7 Go, chargement en ~7,6 s), mais avec des colonnes imbriquées (`list`, `struct`).
4. **CSV** (`en.openfoodfacts.org.products.csv.gz`) : fichier plat séparé par des tabulations (`\t`), encodé en UTF-8.

#### Décision retenue :
* **Format retenu :** Export **CSV** (`en.openfoodfacts.org.products.csv`).
* **Taille du fichier :** ~0,9 Go compressé (`.gz`) → **12,15 Go** décompressé sur disque.
* **Date de l'export :** `2026-10-23`
* **Justification :** Le format CSV brut donne un accès direct et plat à l'intégralité des **211 colonnes** d'origine. En filtrant les colonnes à la source (`usecols`) et en lisant par blocs (`chunksize=50_000`), le chargement complet reste fluide et maîtrisé en mémoire RAM.

---

### 3. Métriques techniques du dataset chargé (CSV)
* **Dimensions brutes :** 4 532 767 lignes × 211 colonnes.
* **Dimensions filtrées (exploration) :** 4 532 767 lignes × 10 colonnes utiles.
* **Empreinte mémoire réelle en RAM (10 colonnes) :** **842,75 Mo** (`memory_usage(deep=True)`).
* **Temps de chargement (CSV par chunks de 50 000) :** **42 s 678 ms**.

---

### 4. Réponses aux 5 questions d'analyse

#### Question 1 : Combien de produits sont vendus en France ?
* **Via le tag normalisé (`countries_tags` contenant `"en:france"`) :** **1 261 274 produits**, soit **27,83 %** du catalogue.
* **Via recherche textuelle libre (`countries` contenant `"fr"`, insensible à la casse) :** **1 269 030 produits** (inclut ~7 756 faux positifs ou saisies non standardisées).

#### Question 2 : Quelle part des produits a un Nutri-Score renseigné ?
* **Nutri-Score numérique renseigné (`nutriscore_score`) :** **1 374 853 produits** / 4 532 767, soit **30,33 %** de la base.
* **Grade valide (`nutriscore_grade` entre A et E) :** **1 374 851 produits** / 4 532 767, soit **30,33 %** de la base (les 99,03 % affichés dans le tableau de remplissage incluent la valeur textuelle `"unknown"`).

#### Question 3 : Quelles sont les 10 marques les plus présentes ?
*(Classement obtenu sur les valeurs brutes avant normalisation de la casse)*

| Rang | Marque (`brands`) | Nombre de produits |
| :--- | :--- | :---: |
| 1 | **Carrefour** | 25 641 |
| 2 | **Auchan** | 18 107 |
| 3 | **Coop** | 14 067 |
| 4 | **Lidl** | 13 804 |
| 5 | **U** | 12 286 |
| 6 | **BonÀrea** | 12 193 |
| 7 | **Aldi** | 11 683 |
| 8 | **Hacendado** | 10 490 |
| 9 | **Tesco** | 10 282 |
| 10 | **Delhaize** | 9 741 |

> **Observation comparative (CSV vs Parquet) :** Dans le fichier CSV, les marques non renseignées sont automatiquement interprétées par `pandas` comme des valeurs nulles (`NaN`) et ignorées par `value_counts()`, plaçant **Carrefour** en tête. À l'inverse, dans le fichier Parquet, les champs vides sont stockés sous forme de chaîne vide `""`, ce qui crée une barre vide en première position si l'on ne filtre pas les chaînes vides au préalable.

#### Question 4 : Quel est le taux de valeurs manquantes sur les nutriments clés ?

| Colonne | Valeurs manquantes (nb) | Taux de manquants (%) | Taux de remplissage (%) |
| :--- | :---: | :---: | :---: |
| `code` | 0 | 0,00 % | 100,00 % |
| `countries` | 22 828 | 0,50 % | 99,50 % |
| `countries_tags` | 22 833 | 0,50 % | 99,50 % |
| `nutriscore_grade` | 44 185 | 0,97 % | 99,03 % *(inclut `"unknown"`)* |
| `product_name` | 335 833 | 7,41 % | 92,59 % |
| `brands` | 1 682 789 | 37,12 % | 62,88 % |
| **`energy_100g`** | **2 296 811** | **50,67 %** | **49,33 %** |
| **`sugars_100g`** | **2 388 528** | **52,69 %** | **47,31 %** |
| **`salt_100g`** | **2 580 977** | **56,94 %** | **43,06 %** |
| `nutriscore_score` | 3 157 914 | 69,67 % | 30,33 % |

#### Question 5 : Qu'est-ce qui est le plus « sale » dans ces données ?
L'audit exploratoire met en évidence 5 problèmes majeurs liés au caractère collaboratif (crowdsourcing) de la base :

1. **Taux de manquants très élevé :** Plus de la moitié des fiches produits n'ont pas de valeurs nutritionnelles renseignées (`energy_100g` à 50,67 %, `sugars_100g` à 52,69 %, `salt_100g` à 56,94 %), et **69,67 %** n'ont pas de Nutri-Score. De plus, `nutriscore_grade` affiche 99,03 % de remplissage apparent car les valeurs manquantes sont remplacées par la chaîne `"unknown"`.
2. **Types de données corrompus :** Les colonnes numériques `energy_100g` et `nutriscore_score` sont typées en `object` (texte) par Pandas à cause de **2 valeurs textuelles invalides** dans chacune de ces colonnes.
3. **Valeurs physiquement impossibles (outliers) :**
   * **308 produits** avec des sucres aberrants (`< 0` ou `> 100 g` pour 100 g de produit).
   * **1 042 produits** avec du sel aberrant (`< 0` ou `> 100 g` pour 100 g de produit).
   * **1 010 produits** avec une énergie aberrante (`< 0` ou `> 4000 kJ` pour 100 g).
4. **Absence de standardisation textuelle :**
   * **22 524 écritures différentes** recensées dans la colonne `countries` (`en:fr`, `France`, `en:france`, etc.).
   * Multiples variantes de casse pour une même marque (ex. `['auchan', 'Auchan', 'AUCHAN', 'AUchan']`), ce qui sous-estime le volume réel des grandes marques dans les classements bruts.
5. **Doublons et codes-barres altérés :** Présence de **60 doublons** sur la clé primaire `code`, et perte des zéros initiaux des codes-barres (ex. `0000054` lu comme `54`) si le type `str` n'est pas forcé dès l'import.
