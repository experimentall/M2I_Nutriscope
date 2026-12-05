# Documentation du Pipeline de Données — NutriScope

Ce document décrit l'orchestration complète du flux de données de NutriScope, de la source CSV filtrée jusqu'au jeu d'entraînement figé pour le Machine Learning.

---

## 1. Schéma du Flux de Données

```text
[data/source/openfoodfacts.fr.csv] (386 465 lignes brutes)
               |
               v  (Etape 1 : clean)
     [src/cleaning.py] ---> [docs/data/rapport_nettoyage.md]
               |
               v
[data/clean/openfoodfacts_clean.csv] (334 323 lignes propres)
               |
     +---------+---------+

     |                   |
     v (Etape 2 : db)    v (Etape 3 : parquet)
[Base PostgreSQL]   [data/parquet/produits/rayon=*]
(Tables OLTP)       (Parquet ZSTD + schema_produits.json)

     |                   |
     v                   v
[Controles SQL]     [Controles DuckDB]
                         |
                         v (Etape 4 : export)
              [src/export_features.py] (Seed = 42, Split 80/20)
                         |
                         v
      [data/exports/features_nutriscore_YYYYMMDD.parquet]
      [data/exports/schema_nutriscore_YYYYMMDD.json] (SHA-256 + Git commit)
```

---

## 2. Prérequis et Configuration

1. **Variables d'environnement (`.env`) :**
   Le pipeline s'appuie sur les variables suivantes à la racine du projet :
   * `CSV_FILE_FILTERED` : chemin vers le CSV France filtré (`./data/source/openfoodfacts.fr.csv`).
   * `CSV_FILE_CLEAN` : chemin de sortie du CSV nettoyé (`./data/clean/openfoodfacts_clean.csv`).
   * `SQL_FILE_BDD_PIPELINE` : chemin du script DDL PostgreSQL.
   * `DATABASE_URL_USER` : chaîne de connexion PostgreSQL (`postgresql+psycopg://...`).
2. **Dossiers ignorés par Git (`.gitignore`) :**
   Les répertoires `data/source/`, `data/clean/`, `data/parquet/` et `data/exports/` sont exclus du dépôt Git et entièrement régénérables par commande.

---

## 3. Commandes d'Exécution (CLI et Makefile)

Le pipeline est orchestré via `python -m src.pipeline` (ou via le `Makefile` à la racine). Chaque étape peut être relancée indépendamment :

| Objectif | Commande Python CLI | Raccourci Makefile | Entrée -> Sortie |
| :--- | :--- | :--- | :--- |
| **Pipeline complet** | `python -m src.pipeline --force` | `make pipeline` | CSV filtré -> BDD + Parquet + Export ML |
| **1. Nettoyage seul** | `python -m src.pipeline --step clean` | `make clean` | CSV filtré -> CSV propre + rapport `.md` |
| **2. Chargement BDD seul** | `python -m src.pipeline --step db` | `make db` | CSV propre -> Tables PostgreSQL + contrôles |
| **3. Parquet seul** | `python -m src.pipeline --step parquet` | `make parquet` | CSV propre -> Parquet partitionné + contrôles |
| **4. Export ML seul** | `python -m src.pipeline --step export --force` | `make export` | Parquet partitionné -> Export daté + `SHA-256` |
| **Tests automatisés** | `python -m pytest -q` | `make test` | Vérification des règles et de l'intégrité |

---

## 4. Durées Moyennes Constatées

*(Mesures relevées dans l'environnement Docker sur les 334 323 produits retenus)*

| Étape | Opérations réalisées | Durée indicative |
| :--- | :--- | :---: |
| **1. Nettoyage (`clean`)** | Lecture CSV, déduplication, bornes physiques, unités, rapport | ~4 à 6 s |
| **2. Base de données (`db`)** | Réinitialisation DDL, insertion par lots (`chunksize=20000`), 5 contrôles SQL | ~25 à 40 s |
| **3. Parquet (`parquet`)** | Conversion DuckDB partitionnée par `rayon` (ZSTD), schéma JSON, contrôles | ~2 à 3 s |
| **4. Export ML (`export`)** | Calcul ratios, stratification déterministe par hachage, calcul `SHA-256` | ~1 à 2 s |
| **Total pipeline complet** | **Enchaînement complet de bout en bout** | **~35 à 50 s** |

---

## 5. Reproductibilité et Règles d'Usage du Jeu Figé

* **Graine et déterminisme :** Le découpage `train` (80 %) / `test` (20 %) est effectué par hachage déterministe de la clé `code` combinée à `SEED = 42`, stratifié sur `nutriscore_grade` (`A` à `E`). Un produit donné reste toujours affecté au même jeu de données.
* **Traçabilité :** Chaque export génère un fichier `schema_nutriscore_YYYYMMDD.json` contenant la date de gel, le hash du commit Git courant, les effectifs exacts par classe et l'empreinte cryptographique `SHA-256` du fichier Parquet.
* **Règle anti-fuite :** Toute imputation statistique (médiane par rayon) ou encodage doit être ajusté uniquement sur la partition `split == 'train'`. Le bloc `split == 'test'` est réservé exclusivement à l'évaluation finale.
