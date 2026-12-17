import os
import re
from pathlib import Path

import chromadb
from chromadb.errors import ChromaError
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

MODELE_EMBED = os.environ.get("LLM_EMBEDDINGS", "qwen3-embedding:0.6b")
CONSIGNE_EMBED = (
    "Given a question about food products or nutrition, "
    "retrieve the passage that answers it"
)
K_DOCS = 5
RACINE = Path(__file__).resolve().parents[2]
DOSSIER_CHROMA = RACINE / "data" / "chroma_db"

_CLIENT_EMBED = OpenAI(
    base_url=os.getenv("LLM_BASE_URL", "http://localhost:11434/v1"),
    api_key=os.getenv("LLM_API_KEY", "ollama"),
)

try:
    _CLIENT_CHROMA = chromadb.PersistentClient(path=str(DOSSIER_CHROMA))
    _COLLECTION_CHROMA = _CLIENT_CHROMA.get_collection("fiche")
except (ChromaError, ValueError, OSError) as e:
    print(f"[AVERTISSEMENT] Impossible de charger ChromaDB ({DOSSIER_CHROMA}) : {e}")
    _COLLECTION_CHROMA = None


def formater_resultat_rag(doc_id: str, doc: str, meta: dict, score: float) -> dict:
    """Formate uniformément un passage issu de ChromaDB (fiche ou document officiel)."""
    type_doc = meta.get("type", "inconnu")
    if type_doc == "fiche_produit":
        nom = meta.get("nom", "Produit inconnu")
        code = meta.get("code", "")
        source_label = (
            f"Open Food Facts — {nom} (code {code})"
            if code
            else f"Open Food Facts — {nom}"
        )
        licence_defaut = "ODbL"
    else:
        source_label = meta.get("source", "Document officiel")
        licence_defaut = "Non précisée"

    return {
        "id": doc_id,
        "type": type_doc,
        "texte": doc,
        "source": source_label,
        "licence": meta.get("licence", licence_defaut),
        "url": meta.get("url", ""),
        "score": score,
    }


def rechercher_sources(
    question: str,
    k_fiches: int = 4,
    k_docs: int = K_DOCS,
) -> list[dict]:
    """Récupère les fiches produits et documents officiels pertinents (exact + sémantique)."""
    if _COLLECTION_CHROMA is None:
        return []

    passages_dict: dict[str, dict] = {}

    # Recherche exacte par code-barres si présent dans la question
    codes_detectes = re.findall(r"\b\d{8,14}\b", question)
    if codes_detectes:
        ids_cibles = [f"fiche_{c}" for c in codes_detectes]
        res_exact = _COLLECTION_CHROMA.get(
            ids=ids_cibles, include=["documents", "metadatas"]
        )
        for doc_id, doc, meta in zip(
            res_exact["ids"], res_exact["documents"], res_exact["metadatas"]
        ):
            passages_dict[doc_id] = formater_resultat_rag(doc_id, doc, meta, score=1.0)

    # Vectorisation de la question avec consigne Qwen3
    requete_formatee = f"Instruct: {CONSIGNE_EMBED}\nQuery: {question}"
    vecteur_q = (
        _CLIENT_EMBED.embeddings.create(model=MODELE_EMBED, input=[requete_formatee])
        .data[0]
        .embedding
    )

    # Recherche sémantique sur les fiches produits
    if k_fiches > 0:
        res_fiches = _COLLECTION_CHROMA.query(
            query_embeddings=[vecteur_q],
            n_results=k_fiches,
            where={"type": {"$eq": "fiche_produit"}},
        )
        for doc_id, doc, meta, dist in zip(
            res_fiches["ids"][0],
            res_fiches["documents"][0],
            res_fiches["metadatas"][0],
            res_fiches["distances"][0],
        ):
            if doc_id not in passages_dict:
                passages_dict[doc_id] = formater_resultat_rag(
                    doc_id, doc, meta, score=round(1 - dist, 3)
                )

    # Recherche sémantique sur les documents officiels
    if k_docs > 0:
        res_docs = _COLLECTION_CHROMA.query(
            query_embeddings=[vecteur_q],
            n_results=k_docs,
            where={"type": {"$eq": "document_officiel"}},
        )
        for doc_id, doc, meta, dist in zip(
            res_docs["ids"][0],
            res_docs["documents"][0],
            res_docs["metadatas"][0],
            res_docs["distances"][0],
        ):
            if doc_id not in passages_dict:
                passages_dict[doc_id] = formater_resultat_rag(
                    doc_id, doc, meta, score=round(1 - dist, 3)
                )

    resultats = list(passages_dict.values())
    # Ajoute la balise exacte [Source X] dans le JSON pour faciliter la citation par le LLM
    for idx, item in enumerate(resultats, start=1):
        item["balise"] = f"[Source {idx}]"

    return resultats
