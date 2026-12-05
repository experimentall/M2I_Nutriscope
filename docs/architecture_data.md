# Architecture des Données — NutriScope

## 1. Séparation des Rôles : Transactionnel (OLTP) vs Analytique (OLAP)

Pour répondre à la fois aux besoins temps réel de l'application web et aux exigences de performance de la Data Science, l'architecture repose sur deux moteurs de stockage complémentaires alimentés par le même pipeline de nettoyage (`src/cleaning.py`) :

```text
[Source CSV Brut] ---> [src/cleaning.py] ---> [CSV Propre (334 323 produits)]
                                                  |
                        +-------------------------+-------------------------+

                        |                                                   |
                        v                                                   v
            [Base PostgreSQL (OLTP)]                           [Parquet Partitionne (OLAP)]
            (Tables normalisees)                               (data/parquet/produits/rayon=*)

                        |                                                   |
                        v                                                   v
        [API FastAPI & Front Streamlit]                        [Exploration, EDA & Pipeline ML]
        - Recherche unitaire par code-barres                   - Scan colonnaire rapide (DuckDB)
        - Fiches produits & authentification                   - Entrainement des modeles
```

### Qui lit quoi ?
* **PostgreSQL (`src/load_db.py`) :** Utilisée exclusivement par l'API FastAPI et l'interface utilisateur. Le schéma relationnel normalisé (`product`, `nutriment`, `brand`, `category`, `category_tag`) garantit l'intégrité référentielle et répond en quelques millisecondes aux recherches unitaires indexées par code-barres (`uq_product_code`).
* **Parquet + DuckDB (`src/export_parquet.py`) :** Utilisé par les notebooks d'exploration, les tableaux de bord analytiques et le pipeline Machine Learning. Stocké en colonnes avec compression `ZSTD` et partitionné physiquement par `rayon` (`pnns_groups_1`).

---

## 2. Validation d'Intégrité PostgreSQL vs Parquet/DuckDB

Les 5 requêtes de contrôle du TP 4 ont été rejouées en DuckDB directement sur `data/parquet/produits/**/*.parquet`. Les résultats sont strictement identiques entre la base relationnelle et le stockage colonnaire :

| Contrôle d'intégrité | PostgreSQL | Parquet + DuckDB | Statut |
| :--- | :---: | :---: | :---: |
| **Produits uniques** | 334 323 | 334 323 | Identique |
| **Marques distinctes** | 42 625 | 42 625 | Identique |
| **Catégories principales** | 14 274 | 14 274 | Identique |
| **Produits sans catégorie** | 0 | 0 | Identique |
| **Doublons sur `code`** | 0 | 0 | Identique |

### Répartition et complétude Nutri-Score par rayon (334 323 produits) :
* **Milk and dairy products :** 56 237 produits (94,45 % avec Nutri-Score)
* **Fish Meat Eggs :** 82 171 produits (94,38 % avec Nutri-Score)
* **Sugary snacks :** 101 934 produits (89,97 % avec Nutri-Score)
* **Cereals and potatoes :** 51 303 produits (89,64 % avec Nutri-Score)
* **Beverages :** 42 678 produits (75,89 % avec Nutri-Score)

---

## 3. Justification des Choix Techniques Parquet (`data/schema_produits.json`)

1. **Partitionnement par `rayon` (`hive_partitioning=true`) :** Le catalogue est découpé en 5 sous-dossiers physiques (`rayon=beverages`, `rayon=sugary-snacks`, etc.). Lorsqu'une requête filtre sur un rayon précis, DuckDB ignore les 4 autres répertoires (*partition pruning*).
2. **Compression `ZSTD` :** Réduit fortement l'empreinte disque tout en offrant une décompression quasi instantanée lors des lectures analytiques.
3. **Typage strict :**
   * `VARCHAR` pour `code` afin de préserver les zéros initiaux des codes-barres EAN-13.
   * `SMALLINT` et `TINYINT` pour les entiers bornés (`additives_n`, `nutriscore_score`, `nova_group`).
   * `FLOAT` (32 bits) pour les nutriments pour 100 g, divisant par deux la taille en mémoire par rapport au `DOUBLE` (64 bits).

---

## 4. Benchmark Comparatif : CSV vs PostgreSQL vs Parquet/DuckDB

Mesures réalisées sur les **334 323 produits nettoyés** (`src/benchmark_stockage.py`), en chronométrant le temps d'exécution (`time.perf_counter`) et le pic d'allocation mémoire dans l'interpréteur Python (`tracemalloc`) :

| Requête analytique | CSV (Pandas) | PostgreSQL (SQLAlchemy) | Parquet + DuckDB | Gain Parquet vs CSV |
| :--- | :---: | :---: | :---: | :---: |
| **R1 : Agrégation macros par rayon** | 0,379 s / 10,4 Mo | 0,137 s / 0,3 Mo | **0,030 s / 0,0 Mo** | **12,6x plus rapide** |
| **R2 : Filtre partition `Beverages` (A/B)** | 0,371 s / 3,5 Mo | 0,057 s / 0,0 Mo | **0,004 s / 0,0 Mo** | **92,7x plus rapide** |
| **R3 : Top 10 marques & score moyen** | 0,401 s / 11,2 Mo | 0,114 s / 0,0 Mo | **0,012 s / 0,0 Mo** | **33,4x plus rapide** |

### Analyse honnête des résultats :
* **L'impact du partitionnement et du stockage colonnaire :** Sur la requête R2 (filtrée sur `rayon = 'beverages'`), DuckDB lit uniquement le sous-dossier concerné et répond en **4 ms** (92,7 fois plus vite que Pandas qui doit parcourir tout le fichier CSV).
* **Limite méthodologique de la mesure mémoire :** `tracemalloc` mesure uniquement la mémoire allouée par Python (`0,0 Mo` pour DuckDB et PostgreSQL car leurs moteurs C++ et serveur gèrent leurs buffers en dehors du tas Python).
* **Complémentarité des deux moteurs :** Si Parquet/DuckDB écrase PostgreSQL sur les agrégations analytiques complètes, PostgreSQL reste indispensable en production pour les lectures unitaires indexées par clé primaire (`code`) et les écritures transactionnelles de l'API.

---

## 5. Préparation du Dataset « Features » (Phase 4)

Le script `src/export_features.py` prépare le dataset analytique destiné au pipeline Machine Learning (`data/exports/features_nutriscore_YYYYMMDD.parquet`) :
* **Filtrage qualité :** Conservation stricte des fiches ayant un `nutriscore_grade` valide (`A` à `E`), les 7 nutriments requis non nuls et physiquement cohérents (`sugars_100g <= carbohydrates_100g`, `saturated-fat_100g <= fat_100g`, `energy-kcal_100g > 0`).
* **Feature engineering déterministe :** Ajout des ratios nutritionnels (`ratio_sugar_carbs`, `ratio_sat_fat`, `ratio_energy_fat`).
* **Traçabilité :** Génération d'un fichier `schema.json` enregistrant le commit Git, la date de gel, la distribution par classe et l'empreinte `SHA-256` du fichier Parquet.
