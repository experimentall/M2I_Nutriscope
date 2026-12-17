import statistics
import time
from datetime import datetime
from pathlib import Path

import httpx

BASE_URL = "http://127.0.0.1:8000/api/v1"
CODE_TEST = "34315743"  # Pain au lait présent dans le catalogue
ROOT = Path(__file__).resolve().parents[3]
DOSSIER_DOC = ROOT / "docs"


def mesurer(client: httpx.Client, methode: str, url: str, n: int = 5, **kwargs) -> dict:
    temps = []
    for _ in range(n):
        t0 = time.perf_counter()
        r = client.request(methode, url, **kwargs)
        r.raise_for_status()
        temps.append((time.perf_counter() - t0) * 1000)

    resultat = {
        "methode": methode,
        "url": url,
        "n": n,
        "min_ms": round(min(temps), 1),
        "moy_ms": round(statistics.mean(temps), 1),
        "max_ms": round(max(temps), 1),
    }
    print(
        f"{methode:4s} {url:<38s} | min: {resultat['min_ms']:7.1f} ms | "
        f"moy: {resultat['moy_ms']:7.1f} ms | max: {resultat['max_ms']:7.1f} ms"
    )
    return resultat


def sauvegarder_markdown(resultats: list[dict], fichier_sortie: Path) -> None:
    fichier_sortie.parent.mkdir(parents=True, exist_ok=True)
    date_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    lignes = [
        "# Mesure de latence par route — API NutriScope",
        "",
        f"*Généré le {date_str} sur `{BASE_URL}`.*",
        "",
        "| Méthode | Route | Appels | Min (ms) | Moyenne (ms) | Max (ms) | Diagnostic production |",
        "| :--- | :--- | :---: | :---: | :---: | :---: | :--- |",
    ]

    for r in resultats:
        if r["moy_ms"] > 1000:
            diag = (
                "Critique (inférence LLM — streaming SSE / file asynchrone recommandé)"
            )
        elif r["moy_ms"] > 100:
            diag = (
                "À optimiser (pré-calculer `scales` et `enregistrements` au démarrage)"
            )
        else:
            diag = "Rapide"

        lignes.append(
            f"| `{r['methode']}` | `{r['url']}` | {r['n']} | "
            f"{r['min_ms']} | **{r['moy_ms']}** | {r['max_ms']} | {diag} |"
        )

    fichier_sortie.write_text("\n".join(lignes) + "\n", encoding="utf-8")
    print(f"\nRapport enregistré dans : {fichier_sortie}")


if __name__ == "__main__":
    with httpx.Client(base_url=BASE_URL, timeout=60.0) as client:
        mesures = []
        mesures.append(mesurer(client, "GET", "/health", n=10))
        mesures.append(
            mesurer(
                client,
                "POST",
                "/auth/login",
                n=5,
                data={"username": "admin", "password": "secret"},
            )
        )

        token = client.post(
            "/auth/login", data={"username": "admin", "password": "secret"}
        ).json()["access_token"]
        client.headers.update({"Authorization": f"Bearer {token}"})

        mesures.append(mesurer(client, "GET", f"/produits/{CODE_TEST}", n=10))
        mesures.append(mesurer(client, "GET", f"/produits/{CODE_TEST}/score", n=10))
        mesures.append(mesurer(client, "GET", f"/produits/{CODE_TEST}/substituts", n=5))
        mesures.append(
            mesurer(
                client,
                "POST",
                "/assistant",
                n=3,
                json={"question": f"Quel est le Nutri-Score de {CODE_TEST} ?"},
            )
        )

    sauvegarder_markdown(mesures, DOSSIER_DOC / "benchmark_latence.md")
