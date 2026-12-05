# M2I_Nutriscope

**Installation:**  
Créer un fichier **.env** à la racine du projet.  
Copier le contenu de **.env.dist** dans **.env**  
Modifier les valeurs des variables d'environnement selon sa configuration locale

```bash
pip install -r requirements.txt
```

**Création du fichier CSV filtré**  
```bash
python -m src.filter_csv
```

**Chargement du schema de la database**  
```bash
python -m src.create_db
```

**Import en BDD**  
```bash
python -m src.load_db
```

**Requêtes de contôle PGSQL**  
```bash
python -m src.run_queries --con pgsql
```

**Lancement pipeline**
```bash
python -m src.pipeline
```

**Conversion parquet**
```bash
python -m src.convert_parquet
```

**Requêtes de contrôle .parquet**
```bash
python -m src.run_queries --con parquet
```

**Export features**
```bash
python -m src.export_features --input-dir ./data/parquet/produits --output-dir ./data/exports --force
```

**Génération notebooks/eda_reference.ipynb**
```bash
python -m jupyter nbconvert --to notebook --execute --inplace notebooks/040_eda_reference.ipynb
```

**Requêtes de contrôle**
```bash
python -m src.control_query_pgsql
python -m src.control_query_parquet
python -m src.benchmark_stockage
```

**Images et corpus RAG**
```bash
python -m src.telecharger_images --liste
python -m src.telecharger_images --rayons chocolats confitures charcuteries fromages yaourts eaux jus sodas
python -m src.corpus.fiches --limite 1000
python -m src.corpus.telecharger --inclure-a-verifier
```

**assistant base**  
notebook: assistant_base.ipynb  

**assistant rag**  
notebook: assistant_rag.ipynb  
```bash
python -m src.assistant_rag.indexer
```

**assistant base + rag**  
notebook: assistant_base_rag.ipynb  

**assistant langchain**  
notebook: langchain.ipynb  
```bash
python -m src.langchain.indexer
```

**mlflow**  
```bash
mlflow server --backend-store-uri sqlite:///mlflow_data/mlflow.db --default-artifact-root ./mlflow_data/mlartifacts --host 127.0.0.1 --port 5000 --workers 1
```

**api**  
http://127.0.0.1:8000/  
```bash
python -m uvicorn src.api.main:app --reload
python -m uvicorn src.api.main:app --host 0.0.0.0 --port 8000 --reload
python -m src.api.generate_api_docs
python -m src.api.scripts.benchmark_api
```

**front**  
http://localhost:8501/  
```bash
python -m streamlit run src/front/app.py --server.headless true
python -m streamlit run src/front/app.py --server.address 0.0.0.0 --server.port 8501 --server.headless true
taskkill /F /IM python.exe
```

**Tests**
```bash
python -m pytest -q
python -m pytest -v tests/test_api.py
python -m pytest -v -s tests/test_api.py::test_login_returns_a_token
```

**Génération requirements.txt**
```bash
pipreqs ./src --force
```

**cache**
```bash
python -c "import pathlib, shutil; [shutil.rmtree(p) for p in pathlib.Path('.').rglob('__pycache__')]"
```

**Divers**
```bash
python -m src.scanner
python -m src.telecharger_images --liste
python -m src.telecharger_images --rayons chocolats confitures charcuteries fromages yaourts eaux jus sodas
python -m src.corpus.fiches --limite 1000
python -m src.corpus.telecharger --inclure-a-verifier
python -m src.assistant_rag.indexer
```