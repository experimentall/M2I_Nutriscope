"""Régénère docs/api.md à partir du document OpenAPI de l'application : le contrat ne se recopie pas à la main.

Usage : python scripts/generate_api_docs.py   (sans lancer de serveur : l'application est importée directement)
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

# Les imports du projet viennent après sys.path.insert : Python doit d'abord connaître le dossier src/.
# « noqa: E402 » demande à l'outil de style (ruff) d'accepter ces imports placés après du code.
from src.api.main import create_app


def main() -> None:
    schema = create_app().openapi()
    title = f"# Contrat de l'API {schema['info']['title']} — version {schema['info']['version']}"
    origin = "Généré par `scripts/generate_api_docs.py` depuis `/openapi.json` : **Swagger fait foi**."
    origin += " Ce fichier n'est qu'une vue lisible."
    lines = [
        title,
        "",
        origin,
        "",
        "| Méthode | Route | Résumé | Codes de réponse | Accès |",
        "|---|---|---|---|---|",
    ]
    for path, operations in schema["paths"].items():
        for method, detail in operations.items():
            # Une route qui déclare une sécurité (OAuth2) demande un jeton ; les autres sont publiques
            access = "jeton" if detail.get("security") else "public"
            codes = ", ".join(detail["responses"])
            lines.append(
                f"| `{method.upper()}` | `{path}` | {detail.get('summary', '')} | {codes} | {access} |"
            )
    lines += ["", "## Schémas (DTO)", ""]
    for name, definition in sorted(schema["components"]["schemas"].items()):
        fields = []
        for field_name in definition.get("properties", {}):
            if field_name in definition.get("required", []):
                fields.append(f"`{field_name}`")
            else:
                fields.append(f"`{field_name}` (facultatif)")
        lines.append(f"- **{name}** : {', '.join(fields) or '—'}")
    (ROOT / "docs" / "api.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    route_count = 0
    for operations in schema["paths"].values():
        route_count += len(operations)
    print(
        f"docs/api.md : {route_count} routes, {len(schema['components']['schemas'])} schémas"
    )


if __name__ == "__main__":
    main()
