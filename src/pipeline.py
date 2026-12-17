import argparse
import os
import time

import pandas as pd
from dotenv import load_dotenv

from src.cleaning import creation_csv_clean, generer_rapport, nettoyer
from src.constant import (
    CSV_SELECTED_NUTRIMENT_COLUMNS,
    DATETIME_TYPE,
    NUMERIC_TYPE,
    TEXT_TYPE,
)
from src.convert_parquet import execute as execute_parquet
from src.create_db import execute as execute_create
from src.export_features import execute as execute_export
from src.load_db import execute as execute_load
from src.run_queries import execute_queries

load_dotenv()

CSV_SOURCE = os.getenv("CSV_FILE_FILTERED", "./data/source/openfoodfacts.fr.csv")
CSV_FILE_CLEAN = os.getenv("CSV_FILE_CLEAN", "./data/source/openfoodfacts.clean.csv")
SQL_FILE_BDD = os.getenv("SQL_FILE_BDD_PIPELINE", "./src/database/schema_pipeline.sql")
NUMERIC = NUMERIC_TYPE + CSV_SELECTED_NUTRIMENT_COLUMNS


def charger_csv(chemin: str, clean: bool = False) -> pd.DataFrame:
    print(f"Chargement du fichier : {chemin}")
    df = pd.read_csv(
        chemin,
        dtype={c: "string" for c in set(TEXT_TYPE)},
        converters={
            col: lambda val: pd.to_numeric(val, errors="coerce") for col in NUMERIC
        },
    )

    if clean:
        for col in DATETIME_TYPE:
            if col in df.columns:
                df[col] = pd.to_datetime(df[col], errors="coerce")

    return df


def etape_clean() -> pd.DataFrame:
    print("\n--- ETAPE 1 : NETTOYAGE ET RAPPORT ---")
    df_brut = charger_csv(CSV_SOURCE, clean=False)
    df_propre, cr_list = nettoyer(df_brut)
    generer_rapport(df_brut, df_propre, cr_list, "./docs/data/rapport_nettoyage.md")
    creation_csv_clean(df_propre)
    return df_propre


def etape_db(df_propre: pd.DataFrame | None = None) -> None:
    print("\n--- ETAPE 2 : BASE DE DONNEES POSTGRESQL ---")
    if df_propre is None:
        df_propre = charger_csv(CSV_FILE_CLEAN, clean=True)
    execute_create()
    execute_load(df_propre)
    execute_queries("pgsql")


def etape_parquet() -> None:
    print("\n--- ETAPE 3 : EXPORT PARQUET PARTITIONNE ---")
    execute_parquet()
    execute_queries("parquet")


def etape_export(force: bool = False) -> None:
    print("\n--- ETAPE 4 : EXPORT FEATURES ML FIGE ---")
    execute_export(force=force)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Orchestrateur du pipeline de donnees NutriScope."
    )
    parser.add_argument(
        "--step",
        type=str,
        choices=["all", "clean", "db", "parquet", "export"],
        default="all",
        help="Etape a executer (defaut: all)",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Forcer l'ecrasement de l'export ML date s'il existe deja",
    )
    args = parser.parse_args()

    debut = time.perf_counter()
    print(f"Demarrage du pipeline (etape = '{args.step}')...")

    if args.step == "all":
        df_propre = etape_clean()
        etape_db(df_propre)
        etape_parquet()
        etape_export(force=args.force)
    elif args.step == "clean":
        etape_clean()
    elif args.step == "db":
        etape_db()
    elif args.step == "parquet":
        etape_parquet()
    elif args.step == "export":
        etape_export(force=args.force)

    duree = time.perf_counter() - debut
    minutes, secondes = divmod(int(duree), 60)
    print(
        f"\nPipeline termine avec succes en {minutes} min {secondes} s ({duree:.2f} s)."
    )


if __name__ == "__main__":
    main()
