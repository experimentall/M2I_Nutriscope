import os
import sys

from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.exc import ArgumentError, SQLAlchemyError

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL_ADMIN")
SQL_FILE_PATH = os.getenv("SQL_FILE_BDD_PIPELINE", "./src/database/schema_pipeline.sql")


def execute() -> None:
    if not DATABASE_URL:
        print("La variable 'DATABASE_URL_ADMIN' est introuvable dans le fichier .env.")
        sys.exit(1)

    if not SQL_FILE_PATH:
        print(
            "La variable 'SQL_FILE_BDD_PIPELINE' est introuvable dans le fichier .env."
        )
        sys.exit(1)

    if not os.path.exists(SQL_FILE_PATH):
        print(f"Le fichier SQL est introuvable : '{SQL_FILE_PATH}'")
        sys.exit(1)

    print(f"Fichier cible détecté : {SQL_FILE_PATH}")

    try:
        with open(SQL_FILE_PATH, encoding="utf-8") as f:
            sql_script = f.read()
        print("Fichier SQL lu avec succès.")
    except (OSError, UnicodeDecodeError) as e:
        print(f"Impossible de lire le fichier SQL : {e}")
        sys.exit(1)

    print("Initialisation du moteur de base de données (SQLAlchemy)...")
    try:
        engine = create_engine(DATABASE_URL)
    except (ArgumentError, ValueError) as e:
        print(f"Configuration de l'engine incorrecte : {e}")
        sys.exit(1)

    print("Ouverture de la connexion et exécution du script...")

    try:
        with engine.begin() as connection:
            connection.execute(text(sql_script))

        print("Toutes les requêtes ont été appliquées avec succès (Commit effectué).")

    except SQLAlchemyError as e:
        print("L'exécution a échoué. Les modifications ont été annulées (Rollback).")
        print(f"Détails de l'erreur SQL : {e}")
        sys.exit(1)

    finally:
        engine.dispose()
        print("Ressources de la base de données libérées.")
