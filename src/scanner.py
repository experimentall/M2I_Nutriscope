import base64
import json
import os
import re
import time
from io import BytesIO
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI
from PIL import Image

load_dotenv()

CURRENT_PATH = Path(__file__).resolve().parent

TAILLE_MAX_IMAGE = (
    640,
    640,
)  # Réduit la taille pour limiter les vision tokens et la VRAM
QUALITE_JPEG = 85  # Bon compromis entre poids Base64 et lisibilité des chiffres
MAX_TOKENS_IDENTIFICATION = 1500  # Évite toute troncature due aux tokens de réflexion
KEEP_ALIVE_VLM = 0  # "5m"        # Durée de maintien du modèle en VRAM/RAM (0 = déchargement immédiat)

CLES_NUTRIMENTS = [
    "kj",
    "kcal",
    "lipides",
    "satures",
    "glucides",
    "sucres",
    "fibres",
    "proteines",
    "sel",
]

# Prompt complet
PROMPT_TEXTE = """Recopie les informations de ce produit au format JSON strict.
Réponds uniquement avec l'objet JSON valide, sans texte avant ni après, et sans balises markdown (```json).

Structure attendue :
{
  "produit": {
    "nom": "texte ou null",
    "code": "texte ou null"
  },
  "base": "100 g" ou "100 ml" ou null,
  "nutriments": {
    "kj": nombre ou null,
    "kcal": nombre ou null,
    "lipides": nombre ou null,
    "satures": nombre ou null,
    "glucides": nombre ou null,
    "sucres": nombre ou null,
    "fibres": nombre ou null,
    "proteines": nombre ou null,
    "sel": nombre ou null
  },
  "inferieur_a": ["liste des clés de nutriments lues avec '<'"]
}

Règles d'extraction :
- Pour "code", lis tous les chiffres imprimés sous les barres, y compris le premier chiffre isolé tout à gauche (13 chiffres pour un EAN-13).
- Utilise le point comme séparateur décimal pour les nombres (ex: 4.5).
- Si une valeur est précédée de '<' (ex: "< 0,5 g"), inscris la valeur numérique (0.5) dans "nutriments" et ajoute le nom de la clé dans "inferieur_a".
- Si une information est absente de l'image, mets null.
"""

# Prompt léger
PROMPT_IMAGE = """Extrais uniquement le nom et le code-barres EAN-13 du produit au format JSON strict, sans texte ni balises markdown :
{"nom": "texte ou null", "code_barres": "chiffres ou null"}
Règle : pour "code_barres", lis tous les chiffres imprimés sous les barres, y compris le premier chiffre isolé tout à gauche (13 chiffres pour un EAN-13)."""

PROVIDER = os.getenv("LLM_PROVIDER", "ollama").lower()

if PROVIDER == "openai":
    CLIENT = OpenAI(
        base_url=os.getenv("LLM_BASE_URL", "https://openrouter.ai"),
        api_key=os.getenv("LLM_API_KEY"),
    )
    MODELE_IMAGE = os.getenv("LLM_IMAGE", "qwen/qwen3-vl-8b-instruct")
else:
    CLIENT = OpenAI(
        base_url=os.getenv("LLM_BASE_URL", "http://localhost:11434/v1"),
        api_key=os.getenv("LLM_API_KEY", "ollama"),
    )
    MODELE_IMAGE = os.getenv("LLM_IMAGE", "qwen3-vl:8b-instruct")


def nettoyer_code_barres(code: str | None) -> str | None:
    """Supprime tous les espaces, tirets ou parasites d'un code-barres."""
    if not code:
        return None
    # Retire tout caractère qui n'est pas un chiffre (ex: espaces entre les blocs EAN-13)
    code_propre = re.sub(r"\D", "", str(code))
    return code_propre or None


def prepare_image(image: str | Path | BytesIO) -> str:
    """Charge, redimensionne et encode l'image en Base64 JPEG."""

    if isinstance(image, BytesIO):
        source = image
    else:
        chemin = Path(image)
        if not chemin.exists():
            chemin = CURRENT_PATH.parent / image
        source = chemin

    with Image.open(source) as img:
        # Conversion en RGB obligatoire pour la sauvegarde JPEG (pas de transparence)
        if img.mode in ("RGBA", "P"):
            img = img.convert("RGB")

        # Redimensionnement proportionnel dans la boîte TAILLE_MAX_IMAGE
        img.thumbnail(TAILLE_MAX_IMAGE)

        # Compression JPEG en mémoire (sans fichier temporaire sur disque) puis encodage Base64
        buffer = BytesIO()
        img.save(buffer, format="JPEG", quality=QUALITE_JPEG)
        image_b64 = base64.b64encode(buffer.getvalue()).decode("ascii")

    return image_b64


# VLM (Vision-Language Model)
def _appeler_vlm(
    image: str | Path | BytesIO, prompt: str, max_tokens: int | None = None
) -> tuple[str, float, int, int]:
    """Envoie l'image et le prompt au modèle vision et retourne le texte brut + les métriques."""
    # Encodage de l'image
    image_b64 = prepare_image(image)
    url_image = f"data:image/jpeg;base64,{image_b64}"

    messages = [
        {
            "role": "user",
            "content": [
                {"type": "text", "text": prompt},
                {"type": "image_url", "image_url": {"url": url_image}},
            ],
        }
    ]

    # Paramètres spécifiques selon le fournisseur
    if PROVIDER == "openai":
        extra_body = {}
    else:
        extra_body = {
            "keep_alive": KEEP_ALIVE_VLM,
            "options": {"num_ctx": 2048},
        }

    debut = time.perf_counter()
    reponse = CLIENT.chat.completions.create(
        model=MODELE_IMAGE,
        messages=messages,
        temperature=0,  # Déterministe pour l'extraction de données
        max_tokens=max_tokens,
        extra_body=extra_body,
    )
    latence_s = round(time.perf_counter() - debut, 2)

    # suppression d'éventuelles balises ```json ... ```
    contenu_brut = (reponse.choices[0].message.content or "").strip()
    contenu_nettoye = re.sub(
        r"^```(?:json)?\s*|\s*```$", "", contenu_brut, flags=re.IGNORECASE
    ).strip()

    tokens_entree = reponse.usage.prompt_tokens if reponse.usage else 0
    tokens_sortie = reponse.usage.completion_tokens if reponse.usage else 0

    return contenu_nettoye, latence_s, tokens_entree, tokens_sortie


def scanner_etiquette(image: str | Path | BytesIO) -> dict:
    """Extrait les informations nutritionnelles et l'identifiant produit via VLM."""

    contenu_nettoye, latence_s, tokens_entree, tokens_sortie = _appeler_vlm(
        image,
        PROMPT_TEXTE,
        max_tokens=MAX_TOKENS_IDENTIFICATION,
    )

    try:
        donnees_lues = json.loads(contenu_nettoye)
    except json.JSONDecodeError as e:
        return {
            "statut": "illisible",
            "erreur": f"Arguments JSON illisibles : {e}",
            "brut": contenu_nettoye,
        }

    produit = donnees_lues.get("produit") or {"nom": None, "code": None}
    produit["code"] = nettoyer_code_barres(produit.get("code"))

    statut = "illisible"
    nutriments = donnees_lues.get("nutriments") or {}

    if produit["code"]:
        statut = "code"
    elif produit["nom"]:
        statut = "nom"
    elif any(v is not None for v in nutriments.values()):
        statut = "nutriments"

    resultat = {
        "statut": statut,
        "produit": produit,
        "base": donnees_lues.get("base"),
        "nutriments": donnees_lues.get("nutriments") or {},
        "inferieur_a": donnees_lues.get("inferieur_a") or [],
        "mesures": {
            "modele": MODELE_IMAGE,
            "latence_s": latence_s,
            "tokens_entree": tokens_entree,
            "tokens_sortie": tokens_sortie,
        },
    }

    return resultat


def chercher_produit(image: str | Path | BytesIO) -> str:
    """Extrait uniquement le code-barres ou le nom du produit depuis une photo."""
    contenu_nettoye, latence_s, tokens_entree, tokens_sortie = _appeler_vlm(
        image,
        PROMPT_IMAGE,
        max_tokens=MAX_TOKENS_IDENTIFICATION,
    )

    mesures = {
        "modele": MODELE_IMAGE,
        "latence_s": latence_s,
        "tokens_entree": tokens_entree,
        "tokens_sortie": tokens_sortie,
    }

    try:
        donnees_lues = json.loads(contenu_nettoye)
    except json.JSONDecodeError:
        print(f"[DEBUG JSON VLM] Réponse brute : {contenu_nettoye!r}")
        return {"identifiant": "", "mesures": mesures}

    code = nettoyer_code_barres(donnees_lues.get("code_barres")) or ""
    nom = (donnees_lues.get("nom") or "").strip()

    return {
        "identifiant": code or nom,
        "mesures": mesures,
    }


if __name__ == "__main__":
    ...
