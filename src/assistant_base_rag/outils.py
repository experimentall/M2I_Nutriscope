import json
import math
import os
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv

from src.assistant_base.garde_fous import normaliser_texte
from src.assistant_base.substitution import (
    NUTRIENT_COLS,
    compute_scales,
    preparation_donnee,
    suggest_substitutes,
)
from src.assistant_base_rag.rag import K_DOCS, rechercher_sources

load_dotenv()

CURRENT_PATH = Path(__file__).resolve().parent.parent


def _nettoyer_nombre(val):
    """Convertit NaN/None en None, sinon arrondit à 2 décimales."""
    if val is None or (isinstance(val, float) and math.isnan(val)):
        return None
    try:
        return round(float(val), 2)
    except (ValueError, TypeError):
        return None


def formater_fiche(ligne: dict) -> dict:
    """Construit une fiche produit conforme au contrat imposé."""
    nutriscore_brut = ligne.get("nutriscore")
    if nutriscore_brut is None or (
        isinstance(nutriscore_brut, float) and math.isnan(nutriscore_brut)
    ):
        nutriscore = None
    else:
        nutriscore = str(nutriscore_brut).strip().upper()
        if nutriscore not in {"A", "B", "C", "D", "E"}:
            nutriscore = None

    incomplet = nutriscore is None
    nutriments = {}
    for col in NUTRIENT_COLS:
        val = _nettoyer_nombre(ligne.get(col))
        if val is None:
            incomplet = True
        nutriments[col] = val

    nom_brut = ligne.get("nom")
    if pd.notna(nom_brut) and str(nom_brut).strip() != "":
        nom = str(nom_brut).strip()
    else:
        nom = "Produit sans nom"

    return {
        "code": str(ligne.get("code", "")).strip(),
        "nom": nom,
        "bio": bool(ligne.get("bio", False)),
        "nutriscore": nutriscore,
        "nutriments": nutriments,
        "incomplet": incomplet,
    }


class CatalogueOutils:
    def __init__(self):
        """
        Les clients externes (OpenAI embeddings et ChromaDB)
        sont instanciés dans assistant.py et injectés ici.
        """
        # source = CURRENT_PATH.parent / os.getenv("PARQUET_SOURCE")
        exports = sorted(Path("data/exports").glob("features_nutriscore_*.parquet"))
        source = str(exports[-1]) if exports else os.getenv("PARQUET_SOURCE")
        self.df = preparation_donnee(source).copy()

        self.df["code_str"] = self.df["code"].astype(str).str.strip()
        self.df["nom_norm"] = self.df["nom"].astype(str).apply(normaliser_texte)
        self.enregistrements = self.df.to_dict(orient="records")
        self.scales = compute_scales(self.enregistrements)

    def executer_appel_brut(self, nom_outil: str, arguments_json: str) -> dict:
        """Valide strictement la demande du modèle avant d'exécuter quoi que ce soit."""
        outils_autorises = {
            "chercher_produit",
            "suggest_substitutes",
            "repondre_source",
        }
        if nom_outil not in outils_autorises:
            return {"erreur": f"Outil inconnu ou non autorisé : '{nom_outil}'."}

        try:
            if isinstance(arguments_json, str):
                args = json.loads(arguments_json)
            else:
                args = arguments_json
        except json.JSONDecodeError as e:
            return {"erreur": f"Arguments JSON illisibles : {e}"}

        if not isinstance(args, dict):
            return {"erreur": "Les arguments doivent former un objet JSON."}

        if nom_outil == "chercher_produit":
            return self._valider_et_chercher_produit(args)

        if nom_outil == "suggest_substitutes":
            return self._valider_et_suggest_substitutes(args)

        if nom_outil == "repondre_source":
            return self._valider_et_repondre_source(args)

    def _valider_et_chercher_produit(self, args: dict) -> dict:
        cles_autorisees = {"nom", "code", "limite"}
        cles_inconnues = set(args.keys()) - cles_autorisees
        if cles_inconnues:
            return {"erreur": f"Argument(s) non autorisé(s) : {sorted(cles_inconnues)}"}

        nom = args.get("nom")
        code = args.get("code")
        limite = args.get("limite", 3)

        if nom is None and code is None:
            return {"erreur": "Vous devez fournir au moins 'nom' ou 'code'."}
        if nom is not None and not isinstance(nom, str):
            return {"erreur": "L'argument 'nom' doit être une chaîne de caractères."}
        if code is not None and not isinstance(code, str):
            return {"erreur": "L'argument 'code' doit être une chaîne de caractères."}
        if (
            isinstance(limite, bool)
            or not isinstance(limite, int)
            or not (1 <= limite <= 5)
        ):
            return {
                "erreur": "L'argument 'limite' doit être un entier compris entre 1 et 5."
            }

        return self.chercher_produit(nom=nom, code=code, limite=limite)

    def _valider_et_suggest_substitutes(self, args: dict) -> dict:
        cles_autorisees = {"code", "k"}
        cles_inconnues = set(args.keys()) - cles_autorisees
        if cles_inconnues:
            return {"erreur": f"Argument(s) non autorisé(s) : {sorted(cles_inconnues)}"}

        code = args.get("code")
        k = args.get("k", 3)

        if code is None or not isinstance(code, str) or code.strip() == "":
            return {
                "erreur": "Vous devez fournir un 'code' produit valide (chaîne non vide)."
            }
        if isinstance(k, bool) or not isinstance(k, int) or not (1 <= k <= 5):
            return {
                "erreur": "L'argument 'k' doit être un entier compris entre 1 et 5."
            }

        return self.suggest_substitutes(code=code, k=k)

    def _valider_et_repondre_source(self, args: dict) -> dict:
        cles_autorisees = {"question", "k_fiches", "k_docs"}
        cles_inconnues = set(args.keys()) - cles_autorisees
        if cles_inconnues:
            return {"erreur": f"Argument(s) non autorisé(s) : {sorted(cles_inconnues)}"}

        question = args.get("question")
        # Défaut à 0 fiche produit pour ne pas polluer les questions théoriques
        k_fiches = args.get("k_fiches", 0)
        # Limite à 3 documents par défaut pour éviter le "Lost in the Middle" sur qwen3:8b
        k_docs = args.get("k_docs", min(3, K_DOCS))

        if question is None or not isinstance(question, str) or question.strip() == "":
            return {
                "erreur": "L'argument 'question' doit être une chaîne de caractères non vide."
            }
        if (
            isinstance(k_fiches, bool)
            or not isinstance(k_fiches, int)
            or not (0 <= k_fiches <= 10)
        ):
            return {
                "erreur": "L'argument 'k_fiches' doit être un entier compris entre 0 et 10."
            }
        if (
            isinstance(k_docs, bool)
            or not isinstance(k_docs, int)
            or not (0 <= k_docs <= 10)
        ):
            return {
                "erreur": "L'argument 'k_docs' doit être un entier compris entre 0 et 10."
            }

        return self.repondre_source(question=question, k_fiches=k_fiches, k_docs=k_docs)

    def chercher_produit(
        self,
        nom: str | None = None,
        code: str | None = None,
        limite: int = 3,
    ) -> dict:
        """Implémentation métier conforme au contrat."""
        if code is not None and code.strip() != "":
            code_clean = code.strip().replace(" ", "")
            resultats = self.df[self.df["code_str"] == code_clean]
        elif nom is not None and nom.strip() != "":
            nom_clean = normaliser_texte(nom.strip())
            resultats = self.df[
                self.df["nom_norm"].str.contains(nom_clean, regex=False, na=False)
            ]
        else:
            return {
                "erreur": "Les arguments 'nom' ou 'code' ne peuvent pas être vides."
            }

        total = len(resultats)
        if total == 0:
            statut = "introuvable"
        elif total == 1:
            statut = "ok"
        else:
            statut = "ambigu"

        fiches = [formater_fiche(row) for _, row in resultats.head(limite).iterrows()]

        return {
            "statut": statut,
            "total": total,
            "produits": fiches,
        }

    def suggest_substitutes(self, code: str, k: int = 3) -> dict:
        """Délègue à src.substitution.suggest_substitutes et formate le retour."""
        code_clean = code.strip().replace(" ", "")
        if self.df[self.df["code_str"] == code_clean].empty:
            return {"statut": "introuvable", "alternatives_saines": []}

        alts = suggest_substitutes(
            code_produit=code_clean,
            enregistrements=self.enregistrements,
            k=k,
            scales=self.scales,
        )

        alternatives_formatees = []
        for alt in alts:
            nom_alt = alt.get("nom")
            if pd.notna(nom_alt) and str(nom_alt).strip() != "":
                nom_propre = str(nom_alt).strip()
            else:
                nom_propre = "Produit sans nom"

            nutriments = {col: _nettoyer_nombre(alt.get(col)) for col in NUTRIENT_COLS}

            alternatives_formatees.append(
                {
                    "code": str(alt.get("code", "")).strip(),
                    "nom": nom_propre,
                    "bio": bool(alt.get("bio", False)),
                    "nutriscore": str(alt.get("nutriscore", "")).strip().upper(),
                    "nutriments": nutriments,
                }
            )

        return {
            "statut": "ok",
            "code_initial": code_clean,
            "alternatives_saines": alternatives_formatees,
        }

    def repondre_source(
        self, question: str, k_fiches: int = 0, k_docs: int = 3
    ) -> dict:
        passages = rechercher_sources(
            question=question,
            k_fiches=k_fiches,
            k_docs=k_docs,
        )

        # Version épurée pour le LLM (sans URL ni métadonnées techniques)
        sources_llm = [
            {
                "id": p.get("id", ""),
                "type": p.get("type", ""),
                "balise": p["balise"],
                "source": p["source"],
                "licence": p["licence"],
                "texte": p["texte"],
            }
            for p in passages
        ]

        return {
            "statut": "introuvable" if not passages else "ok",
            "total": len(passages),
            "sources": sources_llm,
        }
