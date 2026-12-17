import os
import re
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv
from langchain_core.tools import tool
from llama_index.core.vector_stores import MetadataFilter, MetadataFilters

from src.assistant_langchain.garde_fous import normaliser_texte
from src.assistant_langchain.indexer import indexer
from src.assistant_langchain.substitution import (
    NUTRIENT_COLS,
    compute_scales,
    preparation_donnee,
)
from src.assistant_langchain.substitution import (
    suggest_substitutes as substitution_suggest_substitutes,
)

load_dotenv()

CURRENT_PATH = Path(__file__).resolve().parent.parent
TOP_K = 3
SEUIL_SCORE_DOCS = 0.67  # Seuil strict pour les documents officiels rédigés
SEUIL_SCORE_FICHES = 0.60  # Seuil plus souple pour les fiches produits structurées
ECART_SCORE_MAX = 0.04  # Écart maximal autorisé par rapport au meilleur résultat


def _nettoyer_texte(valeur, defaut: str = "") -> str:
    """Remplace None, NaN ou 'nan' par la valeur par défaut."""
    texte = str(valeur).strip() if valeur is not None else ""
    if texte == "" or texte.lower() in {"nan", "none", "null"}:
        return defaut
    return texte


def formater_fiche(ligne: dict) -> dict:
    """Convertit une ligne du catalogue en fiche nutritionnelle JSON standardisée."""
    # Extraction des 7 nutriments bruts (les valeurs manquantes restent None pour l'affichage)
    nutriments = {}
    for col in NUTRIENT_COLS:
        val = ligne.get(col)
        if val is None or (isinstance(val, float) and pd.isna(val)):
            nutriments[col] = None
        else:
            nutriments[col] = round(float(val), 2)

    # Normalisation du Nutri-Score (A-E ou None si absent)
    nutriscore = ligne.get("nutriscore")
    if (
        nutriscore is None
        or (isinstance(nutriscore, float) and pd.isna(nutriscore))
        or str(nutriscore).strip() == ""
    ):
        nutriscore_propre = None
    else:
        nutriscore_propre = str(nutriscore).strip().upper()

    return {
        "code": _nettoyer_texte(ligne.get("code")),
        "nom": _nettoyer_texte(ligne.get("nom"), "Produit sans nom"),
        "marque": _nettoyer_texte(ligne.get("marque"), "Non renseignée"),
        "rayon": _nettoyer_texte(ligne.get("rayon"), "Non renseigné"),
        "nutriscore": nutriscore_propre,
        "bio": bool(ligne.get("bio", False)),
        "incomplet": bool(ligne.get("incomplet", False)),
        "valeurs_100g": nutriments,
    }


class CatalogueOutils:
    """Charge le catalogue produits et expose les outils de recherche et de substitution."""

    def __init__(self):
        exports = sorted(Path("data/exports").glob("features_nutriscore_*.parquet"))
        parquet = str(exports[-1]) if exports else os.getenv("PARQUET_SOURCE")

        if not parquet:
            raise ValueError(
                "La variable d'environnement 'PARQUET_SOURCE' n'est pas définie."
            )

        source = CURRENT_PATH.parent / parquet
        if not source.exists():
            raise FileNotFoundError(f"Fichier catalogue introuvable : {source}")

        self.df = preparation_donnee(source).copy()
        print(f"Nombre de produits dans le catalogue : {len(self.df)}")

        # Uniformisation des codes-barres et normalisation des noms pour la recherche
        self.df["code"] = (
            self.df["code"].astype(str).str.strip().str.replace(" ", "", regex=False)
        )
        self.df["nom_norm"] = self.df["nom"].astype(str).apply(normaliser_texte)

        # # Précalcul des enregistrements et des écarts-types pour le moteur de substitution
        self.enregistrements = self.df.to_dict(orient="records")
        self.scales = compute_scales(self.enregistrements)

        # Chargement de l'index vectoriel ChromaDB existant (sans recalculer les embeddings)
        self.index_rag = indexer(forcer_reconstruction=False)

        self.retriever_fiches = self.index_rag.as_retriever(
            similarity_top_k=TOP_K,
            filters=MetadataFilters(
                filters=[MetadataFilter(key="type", value="fiche_produit")]
            ),
        )

        self.retriever_docs = self.index_rag.as_retriever(
            similarity_top_k=TOP_K,
            filters=MetadataFilters(
                filters=[MetadataFilter(key="type", value="document_officiel")]
            ),
        )

    def obtenir_outils(self) -> list:
        """Instancie et retourne les outils LangChain liés au catalogue."""

        @tool
        def chercher_produit(
            nom: str | None = None,
            code: str | None = None,
            limite: int = 3,
        ) -> dict:
            """
            Recherche un ou plusieurs produits alimentaires dans le catalogue NutriScope
            par code-barres exact ou par nom. Renvoie le Nutri-Score et les valeurs nutritionnelles pour 100 g.
            """
            if (code is None or code.strip() == "") and nom is not None:
                # Si le LLM a glissé le code-barres dans 'nom' (ex: "Jambon (12110245)"), on l'extrait
                match_code = re.search(r"\b(\d{7,14})\b", nom)
                if match_code:
                    code = match_code.group(1)

            if code is not None and code.strip() != "":
                code_clean = code.strip().replace(" ", "")
                resultats = self.df[self.df["code"] == code_clean]
            elif nom is not None and nom.strip() != "":
                nom_clean = normaliser_texte(nom.strip())
                # Priorité à la correspondance exacte unique
                resultats_exacts = self.df[self.df["nom_norm"] == nom_clean]
                if len(resultats_exacts) == 1:
                    resultats = resultats_exacts
                else:
                    # Recherche élargie par sous-chaîne
                    resultats = self.df[
                        self.df["nom_norm"].str.contains(
                            nom_clean, regex=False, na=False
                        )
                    ]
            else:
                return {
                    "erreur": "Les arguments 'nom' ou 'code' ne peuvent pas être vides."
                }

            total = len(resultats)
            if total == 0:
                statut = "introuvable"
                fiches = []
            elif total == 1:
                statut = "ok"
                fiches = [formater_fiche(resultats.iloc[0].to_dict())]
            else:
                statut = "ambigu"
                # Liste allégée pour permettre à l'utilisateur de lever l'ambiguïté
                fiches = [
                    {
                        "code": _nettoyer_texte(row.get("code")),
                        "nom": _nettoyer_texte(row.get("nom"), "Produit sans nom"),
                        "marque": _nettoyer_texte(row.get("marque"), "Non renseignée"),
                        "bio": bool(row.get("bio", False)),
                    }
                    for _, row in resultats.head(limite).iterrows()
                ]

            return {
                "statut": statut,
                "total": total,
                "produits": fiches,
            }

        @tool
        def suggest_substitutes(code: str, k: int = 3) -> dict:
            """
            Recherche des alternatives plus saines du même rayon à partir du code-barres exact d'un produit.
            À appeler UNIQUEMENT si l'utilisateur demande explicitement une alternative ou un produit plus sain,
            après avoir identifié le code-barres du produit initial avec 'chercher_produit'.
            """

            code_clean = code.strip().replace(" ", "")
            if self.df[self.df["code"] == code_clean].empty:
                return {"statut": "introuvable", "alternatives_saines": []}

            alternatives = substitution_suggest_substitutes(
                code=code_clean,
                enregistrements=self.enregistrements,
                k=k,
                scales=self.scales,
            )

            # Formatage identique à chercher_produit pour faciliter la lecture par le LLM
            alternatives_formatees = [
                formater_fiche(alternative) for alternative in alternatives
            ]

            return {
                "statut": "ok",
                "code_initial": code_clean,
                "alternatives_saines": alternatives_formatees,
            }

        @tool(parse_docstring=True)
        def repondre_source(question: str) -> dict:
            """Cherche des informations dans les documents officiels (nutrition, Nutri-Score, PNNS) et dans les fiches produits du catalogue.

            Args:
                question: La question ou le thème recherché, reformulé en une phrase claire.
            """

            docs_officiels = [
                r
                for r in self.retriever_docs.retrieve(question)
                if (r.score or 0.0) >= SEUIL_SCORE_DOCS
            ]
            fiches_produits = [
                r
                for r in self.retriever_fiches.retrieve(question)
                if (r.score or 0.0) >= SEUIL_SCORE_FICHES
            ]
            docs = docs_officiels + fiches_produits

            # Écart maximal par rapport au meilleur résultat retenu pour éliminer le bruit
            if docs:
                meilleur_score = max((r.score or 0.0) for r in docs)
                seuil_dynamique = meilleur_score - ECART_SCORE_MAX
                resultats = sorted(
                    [r for r in docs if (r.score or 0.0) >= seuil_dynamique],
                    key=lambda r: r.score or 0.0,
                    reverse=True,
                )[:TOP_K]
            else:
                resultats = []

            if not resultats:
                return {
                    "statut": "introuvable",
                    "passages": [],
                    "sources": [],
                }

            passages = []
            sources_vues = {}

            for r in resultats:
                meta = r.node.metadata or {}
                code = meta.get("code")

                # Si le nœud est une fiche produit (présence d'un code-barres)
                if code:
                    nom_produit = meta.get("nom", "Produit sans nom")
                    nom_source = f"Open Food Facts — {nom_produit} ({code})"
                    url = meta.get("url", "")
                    licence = meta.get("licence", "ODbL")
                else:
                    nom_source = meta.get("source", "Document officiel")
                    url = meta.get("url", "")
                    licence = meta.get("licence", "")

                passages.append(
                    {
                        "source": nom_source,
                        "contenu": r.node.get_content(),
                    }
                )

                cle = (nom_source, url)
                if cle not in sources_vues:
                    sources_vues[cle] = {
                        "source": nom_source,
                        "url": url,
                        "licence": licence,
                    }

            return {
                "statut": "ok",
                "passages": passages,
                "sources": list(sources_vues.values()),
            }

        return [chercher_produit, suggest_substitutes, repondre_source]


if __name__ == "__main__":
    catalogue = CatalogueOutils()
    for outil in catalogue.obtenir_outils():
        print(outil.name, "|", outil.description.strip())
