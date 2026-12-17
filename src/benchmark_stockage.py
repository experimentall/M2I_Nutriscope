import os
import time
import tracemalloc

import duckdb
import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine, text

load_dotenv()

CSV_CLEAN = os.getenv("CSV_FILE_CLEAN", "./data/clean/openfoodfacts_clean.csv")
PARQUET_DIR = "./data/parquet/produits/**/*.parquet"
DATABASE_URL = os.getenv("DATABASE_URL_USER")


def mesurer(fonction, *args):
    """Mesure le temps d'execution (secondes) et le pic memoire Python (Mo)."""
    tracemalloc.start()
    debut = time.perf_counter()
    resultat = fonction(*args)
    duree = time.perf_counter() - debut
    _, pic_memoire = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    return resultat, round(duree, 4), round(pic_memoire / (1024 * 1024), 2)


# --- REQUETE 1 : Agregation par rayon (moyenne sucres et sel) ---
def r1_csv():
    df = pd.read_csv(
        CSV_CLEAN,
        usecols=["pnns_groups_1", "sugars_100g", "salt_100g"],
        low_memory=False,
    )
    return df.groupby("pnns_groups_1")[["sugars_100g", "salt_100g"]].mean()


def r1_pg(engine):
    query = """
        SELECT p.pnns_groups_1, AVG(n.sugars_100g), AVG(n.salt_100g)
        FROM product p JOIN nutriment n ON p.id = n.product_id
        GROUP BY p.pnns_groups_1
    """
    with engine.connect() as conn:
        return conn.execute(text(query)).fetchall()


def r1_parquet():
    return duckdb.execute(f"""
        SELECT pnns_groups_1, AVG(sugars_100g), AVG("salt_100g")
        FROM read_parquet('{PARQUET_DIR}', hive_partitioning=true)
        GROUP BY pnns_groups_1
    """).fetchall()


# --- REQUETE 2 : Filtre cible sur une partition ('beverages') + Nutri-Score ---
def r2_csv():
    df = pd.read_csv(
        CSV_CLEAN,
        usecols=["pnns_groups_1", "nutriscore_grade", "energy-kcal_100g"],
        low_memory=False,
    )
    sub = df[
        (df["pnns_groups_1"] == "Beverages") & (df["nutriscore_grade"].isin(["A", "B"]))
    ]
    return len(sub), sub["energy-kcal_100g"].mean()


def r2_pg(engine):
    query = """
        SELECT COUNT(*), AVG(n.energy_kcal_100g)
        FROM product p JOIN nutriment n ON p.id = n.product_id
        WHERE p.pnns_groups_1 = 'Beverages' AND p.nutriscore_grade IN ('A', 'B')
    """
    with engine.connect() as conn:
        return conn.execute(text(query)).fetchone()


def r2_parquet():
    # DuckDB ne lit que le dossier rayon=beverages grace au partitionnement Hive
    return duckdb.execute(f"""
        SELECT COUNT(*), AVG("energy-kcal_100g")
        FROM read_parquet('{PARQUET_DIR}', hive_partitioning=true)
        WHERE rayon = 'beverages' AND nutriscore_grade IN ('A', 'B')
    """).fetchone()


# --- REQUETE 3 : Top 10 marques avec score moyen ---
def r3_csv():
    df = pd.read_csv(
        CSV_CLEAN, usecols=["brands", "nutriscore_score"], low_memory=False
    )
    return (
        df.dropna(subset=["brands"])
        .groupby("brands")
        .agg(n=("nutriscore_score", "count"), moy=("nutriscore_score", "mean"))
        .sort_values("n", ascending=False)
        .head(10)
    )


def r3_pg(engine):
    query = """
        SELECT brands, COUNT(nutriscore_score) AS n, AVG(nutriscore_score)
        FROM product WHERE brands IS NOT NULL
        GROUP BY brands ORDER BY n DESC LIMIT 10
    """
    with engine.connect() as conn:
        return conn.execute(text(query)).fetchall()


def r3_parquet():
    return duckdb.execute(f"""
        SELECT brands, COUNT(nutriscore_score) AS n, AVG(nutriscore_score)
        FROM read_parquet('{PARQUET_DIR}', hive_partitioning=true)
        WHERE brands IS NOT NULL
        GROUP BY brands ORDER BY n DESC LIMIT 10
    """).fetchall()


def execute():
    engine = create_engine(DATABASE_URL)
    tests = [
        ("R1 - Agregation macros par rayon", r1_csv, lambda: r1_pg(engine), r1_parquet),
        (
            "R2 - Filtre partition Beverages (A/B)",
            r2_csv,
            lambda: r2_pg(engine),
            r2_parquet,
        ),
        (
            "R3 - Top 10 marques et score moyen",
            r3_csv,
            lambda: r3_pg(engine),
            r3_parquet,
        ),
    ]

    print(
        f"{'Requete':<38} | {'CSV (s / Mo)':<18} | {'PostgreSQL (s / Mo)':<20} | {'Parquet+DuckDB (s / Mo)':<22}"
    )
    print("-" * 105)

    for nom, fn_csv, fn_pg, fn_pq in tests:
        _, t_csv, m_csv = mesurer(fn_csv)
        _, t_pg, m_pg = mesurer(fn_pg)
        _, t_pq, m_pq = mesurer(fn_pq)
        print(
            f"{nom:<38} | {t_csv:>6.3f}s / {m_csv:>5.1f}Mo | {t_pg:>8.3f}s / {m_pg:>5.1f}Mo | {t_pq:>10.3f}s / {m_pq:>5.1f}Mo"
        )

    engine.dispose()


if __name__ == "__main__":
    execute()
