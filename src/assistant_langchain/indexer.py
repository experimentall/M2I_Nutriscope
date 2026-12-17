import contextlib
import json
import os
from pathlib import Path

import chromadb
from chromadb import Collection
from chromadb.errors import NotFoundError
from dotenv import load_dotenv
from llama_index.core import Document, Settings, StorageContext, VectorStoreIndex
from llama_index.core.node_parser import SentenceSplitter
from llama_index.embeddings.ollama import OllamaEmbedding
from llama_index.embeddings.openai import OpenAIEmbedding
from llama_index.vector_stores.chroma import ChromaVectorStore

load_dotenv()

RACINE = Path(__file__).resolve().parents[2]
DOSSIER_FICHES = RACINE / "data" / "corpus" / "fiches"
DOSSIER_DOCS = RACINE / "data" / "corpus" / "documents"
DOSSIER_CHROMA = RACINE / "data" / "chroma_db"
COLLECTION_NAME = "fiche"
CLES = ("code", "nom", "marque", "rayon", "nutriscore", "source", "licence")

PROVIDER = os.getenv("LLM_PROVIDER", "ollama").lower()
MODELE_EMBED = os.getenv("LLM_EMBEDDINGS", "qwen/qwen3-embedding-8b")

if PROVIDER == "openai":
    Settings.embed_model = OpenAIEmbedding(
        model_name=MODELE_EMBED,
        api_base=os.getenv("LLM_BASE_URL", "https://openrouter.ai"),
        api_key=os.getenv("LLM_API_KEY"),
        embed_batch_size=32,
    )
else:
    OLLAMA_URL = (
        os.getenv("LLM_BASE_URL", "http://localhost:11434/v1")
        .replace("/v1", "")
        .rstrip("/")
    )
    Settings.embed_model = OllamaEmbedding(
        model_name=MODELE_EMBED,
        base_url=OLLAMA_URL,
        embed_batch_size=32,
    )


def preparer_metadonnees(meta: dict[str, str]) -> dict[str, str]:
    """Filtre les clés utiles et nettoie les valeurs manquantes ou parasites."""
    resultat = {}
    for cle in CLES:
        val = meta.get(cle)
        if val is None:
            continue

        val_str = str(val).replace(", null", "").replace("null,", "").strip()
        if val_str and val_str.lower() not in {"none", "nan", "null", "non renseigné"}:
            resultat[cle] = val_str

    return resultat


def preparer_noeuds() -> list:
    """Charge les fiches (1 fiche = 1 nœud) et découpe les documents officiels avec SentenceSplitter."""
    noeuds = []

    # Fiches produits : 1 fiche = 1 nœud intact (sans découpage)
    meta_fiches_path = DOSSIER_FICHES / "metadonnees.jsonl"
    if meta_fiches_path.exists():
        infos = [
            json.loads(ligne)
            for ligne in meta_fiches_path.read_text(encoding="utf-8").splitlines()
            if ligne.strip()
        ]
        fiches_docs = [
            Document(
                id_=f"fiche_{info['code']}",
                text=chemin_txt.read_text(encoding="utf-8").strip(),
                metadata=preparer_metadonnees(info) | {"type": "fiche_produit"},
                excluded_embed_metadata_keys=["code", "source", "licence", "type"],
            )
            for info in infos
            if (chemin_txt := DOSSIER_FICHES / f"{info['code']}.txt").exists()
        ]
        noeuds_fiches = SentenceSplitter(
            chunk_size=10_000, chunk_overlap=0
        ).get_nodes_from_documents(fiches_docs)
        for n in noeuds_fiches:
            n.id_ = (
                n.ref_doc_id
            )  # Conserve l'ID exact 'fiche_{code}' pour l'idempotence dans Chroma
        noeuds.extend(noeuds_fiches)

    # Documents officiels : découpés en morceaux avec chevauchement
    manifeste_path = DOSSIER_DOCS / "manifeste.jsonl"
    if manifeste_path.exists():
        sources_uniques = {
            info["id"]: info
            for ligne in manifeste_path.read_text(encoding="utf-8").splitlines()
            if ligne.strip() and (info := json.loads(ligne))
        }

        docs_officiels = []
        for doc_id, info in sources_uniques.items():
            chemin_txt = DOSSIER_DOCS / f"{doc_id}.txt"
            if not chemin_txt.exists():
                continue

            contenu = chemin_txt.read_text(encoding="utf-8")
            parties = contenu.split("\n\n", 1)
            entete = parties[0]
            corps = parties[1].strip() if len(parties) > 1 else contenu.strip()
            titre_source = entete.splitlines()[0].replace("Source : ", "").strip()

            docs_officiels.append(
                Document(
                    id_=f"doc_{doc_id}",
                    text=f"{titre_source}\n\n{corps}",
                    metadata={
                        "type": "document_officiel",
                        "source": titre_source,
                        "url": info["url"],
                        "licence": info["licence"],
                    },
                    excluded_embed_metadata_keys=["type", "url", "licence"],
                )
            )

        decoupeur = SentenceSplitter(chunk_size=1000, chunk_overlap=200)
        noeuds_docs = decoupeur.get_nodes_from_documents(docs_officiels)
        for idx, n in enumerate(noeuds_docs):
            n.id_ = f"{n.ref_doc_id}_chunk_{idx}"
        noeuds.extend(noeuds_docs)

    return noeuds


def obtenir_collection_chroma(reinitialiser: bool = False) -> Collection:
    """Ouvre ou crée la collection ChromaDB persistée sur disque."""
    DOSSIER_CHROMA.mkdir(parents=True, exist_ok=True)
    client_chroma = chromadb.PersistentClient(path=str(DOSSIER_CHROMA))

    if reinitialiser:
        with contextlib.suppress(NotFoundError, ValueError):
            client_chroma.delete_collection(name=COLLECTION_NAME)

    return client_chroma.get_or_create_collection(
        name=COLLECTION_NAME,
        metadata={"hnsw:space": "cosine"},
    )


def indexer(forcer_reconstruction: bool = True) -> VectorStoreIndex:
    """Indexe les nœuds dans ChromaDB ou charge l'index existant."""
    collection = obtenir_collection_chroma(reinitialiser=forcer_reconstruction)
    vector_store = ChromaVectorStore(chroma_collection=collection)

    # Si l'index existe déjà et qu'on ne force pas la reconstruction, on le recharge directement
    if not forcer_reconstruction and collection.count() > 0:
        print(f"Chargement de l'index Chroma existant ({collection.count()} nœuds)...")
        return VectorStoreIndex.from_vector_store(vector_store=vector_store)

    print("Préparation des nœuds...")
    noeuds = preparer_noeuds()
    if not noeuds:
        raise FileNotFoundError("Aucun document ou fiche trouvé dans data/corpus.")

    print(
        f"Vectorisation et insertion de {len(noeuds)} nœuds dans ChromaDB avec {MODELE_EMBED}..."
    )
    storage_context = StorageContext.from_defaults(vector_store=vector_store)
    index = VectorStoreIndex(
        nodes=noeuds,
        storage_context=storage_context,
        show_progress=True,
    )

    print(
        f"Indexation terminée : {collection.count()} nœuds disponibles dans {DOSSIER_CHROMA}."
    )
    return index


if __name__ == "__main__":
    index = indexer(forcer_reconstruction=True)

    # Test du retriever LlamaIndex branché sur ChromaDB
    # retriever = index.as_retriever(similarity_top_k=3)
    # for r in retriever.retrieve("Comment est calculé le Nutri-Score ?"):
    #     print(f"{r.score:.3f} | [{r.node.metadata.get('type')}] {r.node.get_content()[:80]}...")
