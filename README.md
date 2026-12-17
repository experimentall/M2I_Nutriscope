# M2I_Nutriscope

Application d'analyse nutritionnelle, de recommandation d'alternatives saines et d'assistance conversationnelle basée sur les données ouvertes **Open Food Facts** (périmètre France).

---

## Installation sur machine vierge

### Prérequis
* Docker & Docker Compose (ou Python 3.12 + PostgreSQL 16 en local)
* Espace disque libre : ~15 Go pour le téléchargement et l'extraction du dump brut

### Étapes de démarrage
1. **Cloner le dépôt et configurer l'environnement :**
   ```bash
   cp .env.dist .env
   ```
   *(Adapter les variables dans `.env` si nécessaire, notamment `DATABASE_URL_USER` et les chemins `data/`).*

2. **Démarrer les conteneurs (Application + PostgreSQL) :**
   ```bash
   docker compose up -d --build
   ```
   *(Si vous travaillez hors Docker, installez les dépendances : `pip install -r requirements.txt`).*

3. **Récupérer la source Open Food Facts :**
   Télécharger le dump CSV depuis `https://openfoodfacts.org`, le décompresser et le placer dans :
   `data/source/en.openfoodfacts.org.products.csv`

4. **Préparer le périmètre France (filtrage initial) :**
   ```bash
   python -m src.filter_csv
   ```

---

## Exécution du Pipeline de Données

Le pipeline complet nettoie les données, génère le rapport qualité, alimente PostgreSQL, exporte les Parquet partitionnés et fige le jeu d'entraînement ML :

```bash
# Exécution complète (ou via : make pipeline)
python -m src.pipeline --force
```

### Relancer une étape individuellement
```bash
python -m src.pipeline --step clean            # 1. Nettoyage CSV + rapport_nettoyage.md
python -m src.pipeline --step db               # 2. Création tables + chargement PostgreSQL
python -m src.pipeline --step parquet          # 3. Export Parquet partitionné par rayon
python -m src.pipeline --step export --force   # 4. Export ML figé (train/test + SHA-256)
```

---

## Lancement des Services (API, Front, MLflow)

* **API FastAPI** (`http://localhost:8000/docs`) :
  ```bash
  python -m uvicorn src.api.main:app --host 0.0.0.0 --port 8000 --reload
  ```
* **Interface Front Streamlit** (`http://localhost:8501/`) :
  ```bash
  python -m streamlit run src/front/app.py --server.address 0.0.0.0 --server.port 8501 --server.headless true
  ```
* **Serveur de suivi MLflow** (`http://localhost:5000/`) :
  ```bash
  mlflow server --backend-store-uri sqlite:///mlflow_data/mlflow.db --default-artifact-root ./mlflow_data/mlartifacts --host 0.0.0.0 --port 5000 --workers 1
  ```

---

## Entraînement du Modèle ML (Nutri-Score)

Entraîne le pipeline complet retenu (**LightGBM** avec hyperparamètres optimisés) sur le jeu d'export figé et génère le fichier `models/LightGBM_nutriscope.pkl` :

```bash
python -m src.train_modele_nutriscore
```

---

## Assistants IA & RAG

* **Assistant de base :** `notebooks/assistant_base.ipynb`
* **Assistant RAG :** `notebooks/assistant_rag.ipynb`
  ```bash
  python -m src.assistant_rag.indexer
  ```
* **Assistant base + RAG :** `notebooks/assistant_base_rag.ipynb`
* **Assistant LangChain :** `notebooks/langchain.ipynb`
  ```bash
  python -m src.assistant_langchain.indexer
  ```

---

## Tests Automatisés

```bash
# Lancer toute la suite de tests (ou via : make test)
python -m pytest -q

# Tester uniquement l'API
python -m pytest -v tests/test_api.py

# Lancer les tests unitaires et API rapides (exécutés dans le pipeline CI, voir pyproject.toml)
python -m pytest -m "not modele" -q

# Lancer uniquement la porte qualité du modèle ML (nécessite models/LightGBM_nutriscope.pkl)
python -m pytest -m modele -v
```

---

## Test qualité du code

```bash
ruff check ./src
```
---

## Commandes Complémentaires (Audit, RAG, Notebooks)

### Requêtes de contrôle qualité et Benchmarks
```bash
python -m src.run_queries --con pgsql     # Contrôle qualité SQL (génère docs/data/controle_pgsql.md)
python -m src.run_queries --con parquet   # Contrôle qualité DuckDB (génère docs/data/controle_parquet.md)
python -m src.control_query_pgsql         # Audit volumétrie PostgreSQL
python -m src.control_query_parquet       # Audit volumétrie Parquet/DuckDB
python -m src.benchmark_stockage          # Benchmark temps/mémoire CSV vs PGSQL vs Parquet
```

### Documentation, Benchmark API et Scanner
```bash
python -m src.api.generate_api_docs
python -m src.api.scripts.benchmark_api
python -m src.scanner
```

### Images et Corpus RAG
```bash
python -m src.telecharger_images --liste
python -m src.telecharger_images --rayons chocolats confitures charcuteries fromages yaourts eaux jus sodas
python -m src.corpus.fiches --limite 1000
python -m src.corpus.telecharger --inclure-a-verifier
```

### Exécution des Notebooks
```bash
python -m jupyter nbconvert --to notebook --execute --inplace notebooks/040_eda_reference.ipynb
```

### Maintenance
```bash
python -c "import pathlib, shutil; [shutil.rmtree(p) for p in pathlib.Path('.').rglob('__pycache__')]"
pipreqs ./src --force
# Arrêt forcé sous Windows si un serveur reste bloqué :
# taskkill /F /IM python.exe
```
