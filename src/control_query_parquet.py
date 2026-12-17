import duckdb

PARQUET_PATH = "data/parquet/produits/**/*.parquet"


def execute() -> None:
    con = duckdb.connect()

    print("\n---- VOLUMETRIE PARQUET ----")
    total_produits = con.execute(f"""
        SELECT COUNT(*) FROM read_parquet('{PARQUET_PATH}', hive_partitioning=true)
    """).fetchone()[0]
    total_marques = con.execute(f"""
        SELECT COUNT(DISTINCT brands) FROM read_parquet('{PARQUET_PATH}', hive_partitioning=true)
        WHERE brands IS NOT NULL AND TRIM(brands) != ''
    """).fetchone()[0]
    total_categories = con.execute(f"""
        SELECT COUNT(DISTINCT main_category) FROM read_parquet('{PARQUET_PATH}', hive_partitioning=true)
        WHERE main_category IS NOT NULL
    """).fetchone()[0]

    print(f"Total produits   : {total_produits:,}")
    print(f"Total marques    : {total_marques:,}")
    print(f"Total categories : {total_categories:,}")

    print("\n---- PRODUITS SANS CATEGORIE ----")
    sans_cat = con.execute(f"""
        SELECT COUNT(*) FROM read_parquet('{PARQUET_PATH}', hive_partitioning=true)
        WHERE main_category IS NULL OR TRIM(main_category) = ''
    """).fetchone()[0]
    print(f"Total : {sans_cat:,}")

    print("\n---- TOP 10 MARQUES ----")
    top_marques = con.execute(f"""
        SELECT brands, COUNT(*) AS total_products
        FROM read_parquet('{PARQUET_PATH}', hive_partitioning=true)
        WHERE brands IS NOT NULL AND TRIM(brands) != ''
        GROUP BY brands
        ORDER BY total_products DESC
        LIMIT 10
    """).fetchall()
    for marque, nb in top_marques:
        print(f"{marque} : {nb:,}")

    print("\n---- COMPLETUDE NUTRISCORE PAR RAYON ----")
    completude = con.execute(f"""
        SELECT
            COALESCE(pnns_groups_1, 'Rayon inconnu') AS rayon,
            COUNT(*) AS total_products,
            COUNT(nutriscore_grade) AS products_with_nutriscore,
            ROUND(COUNT(nutriscore_grade) * 100.0 / NULLIF(COUNT(*), 0), 4) AS completeness_pct
        FROM read_parquet('{PARQUET_PATH}', hive_partitioning=true)
        GROUP BY pnns_groups_1
        ORDER BY completeness_pct DESC, total_products DESC
    """).fetchall()
    for rayon, total, avec_ns, pct in completude:
        print(
            f"Rayon: {rayon} | Total: {total:,} | Avec NS: {avec_ns:,} | Completude: {pct}%"
        )

    print("\n---- DOUBLONS CODE RESTANTS ----")
    doublons = con.execute(f"""
        SELECT code, COUNT(*) AS nb
        FROM read_parquet('{PARQUET_PATH}', hive_partitioning=true)
        GROUP BY code
        HAVING COUNT(*) > 1
    """).fetchall()
    print(f"Doublons trouves : {len(doublons)}")


if __name__ == "__main__":
    execute()
