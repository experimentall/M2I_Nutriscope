import json
import os
import time
from contextlib import nullcontext

import mlflow
from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain_core.messages import AIMessage, HumanMessage
from langchain_ollama import ChatOllama
from langgraph.errors import GraphRecursionError

from src.assistant_langchain.garde_fous import verifier_requete_medicale
from src.assistant_langchain.outils import CatalogueOutils
from src.assistant_langchain.prompts import (
    VERSION_PROMPT_DEFAUT,
    construire_prompt_systeme,
    formater_question_utilisateur,
)

load_dotenv()

TEMPERATURE = 0
NUM_PREDICT = 1000
MAX_HISTORIQUE = 6  # Conserve les 3 derniers échanges (3 questions + 3 réponses)


class Assistant:
    """Assistant nutritionnel basé sur LangChain et un LLM local ou compatible OpenAI."""

    def __init__(
        self,
        catalogue_outils: CatalogueOutils,
        version_prompt: str = VERSION_PROMPT_DEFAUT,
    ):
        self.mlflow_actif = os.getenv("MLFLOW_ENABLED", "true").lower() in {
            "1",
            "true",
            "yes",
            "oui",
        }

        # Configuration du suivi MLflow en local
        if self.mlflow_actif:
            mlflow.set_tracking_uri(
                os.getenv("MLFLOW_URL", "http://localhost:5000")
            )  # Optionnel (utilise ./mlruns par défaut si omis)
            mlflow.set_experiment(
                os.getenv("MLFLOW_EXPERIMENT_NAME", "NutriScope-Agent")
            )
            mlflow.langchain.autolog(
                disable=False
            )  # Active le traçage automatique de l'agent et des outils
            self.demander = mlflow.trace(name="NutriScope_Demander", span_type="CHAIN")(
                self.demander
            )
        else:
            mlflow.langchain.autolog(disable=True)

        self.model = os.getenv("LLM_MODEL", "qwen3:8b")
        self.provider = os.getenv("LLM_PROVIDER", "ollama").lower()
        raw_url = os.getenv("LLM_BASE_URL", "http://localhost:11434/v1")
        self.api_key = os.getenv("LLM_API_KEY", "ollama")
        self.outils = catalogue_outils.obtenir_outils()

        self.version_prompt = version_prompt
        self.system_prompt = construire_prompt_systeme(version_prompt)

        if self.provider == "openai":
            from langchain_openai import ChatOpenAI

            self.base_url = raw_url.rstrip("/")
            self.llm = ChatOpenAI(
                model=self.model,
                base_url=self.base_url,
                api_key=self.api_key,
                temperature=TEMPERATURE,
                max_tokens=NUM_PREDICT,
            )
        elif self.provider == "anthropic":
            from langchain_openai import ChatOpenAI

            self.base_url = raw_url.rstrip("/")
            self.llm = ChatOpenAI(
                model=self.model,
                base_url=self.base_url,
                api_key=self.api_key,
                temperature=None,
                max_tokens=NUM_PREDICT,
                extra_body={"reasoning": {"effort": "low"}},
            )
        else:
            self.base_url = raw_url.replace("/v1", "").rstrip("/")
            self.llm = ChatOllama(
                model=self.model,
                base_url=self.base_url,
                temperature=TEMPERATURE,
                reasoning=False,
                num_predict=NUM_PREDICT,
            )

        self.agent = create_agent(
            self.llm,
            tools=self.outils,
            system_prompt=self.system_prompt,
        )
        self.historique: list[HumanMessage | AIMessage] = []

    def reinitialiser(self) -> None:
        """Vide l'historique de conversation entre deux scénarios."""
        self.historique = []

    def demander(self, question: str) -> dict:
        """Traite une question utilisateur et retourne la réponse et les métriques d'exécution."""
        debut = time.perf_counter()

        contexte_run = (
            mlflow.start_run(run_name=f"requete_{int(time.time())}")
            if self.mlflow_actif
            else nullcontext()
        )

        # Ouverture d'une run MLflow pour enregistrer les paramètres et métriques de ce tour
        with contexte_run:
            if self.mlflow_actif:
                mlflow.log_params(
                    {
                        "modele": self.model,
                        "provider": self.provider,
                        "version_prompt": self.version_prompt,
                        "temperature": TEMPERATURE,
                        "taille_historique": len(self.historique),
                    }
                )

            # Blocage des requêtes médicales avant appel au LLM
            refus_medical = verifier_requete_medicale(question)
            if refus_medical:
                latence = round(time.perf_counter() - debut, 3)
                self.historique.extend(
                    [
                        HumanMessage(content=question),
                        AIMessage(content=refus_medical),
                    ]
                )

                if self.mlflow_actif:
                    mlflow.log_metrics(
                        {
                            "latence_s": latence,
                            "tokens_entree": 0,
                            "tokens_sortie": 0,
                            "tokens_total": 0,
                            "nb_appels_outils": 0,
                        }
                    )
                    mlflow.set_tag("statut_final", "blocage_medical")
                    mlflow.log_dict(
                        {
                            "question": question,
                            "reponse": refus_medical,
                            "statut": "blocage_medical",
                            "appels_outils": [],
                        },
                        "echange.json",
                    )

                return {
                    "modele": self.model,
                    "latence_s": latence,
                    "tokens_entree": 0,
                    "tokens_sortie": 0,
                    "appels_outils": [],
                    "reponse": refus_medical,
                }

            # Encapsulation de la question dans des balises <question> pour la séparer des consignes
            question_balisee = formater_question_utilisateur(question)
            # Préparation du contexte avec fenêtre glissante d'historique
            historique_actif = self.historique[-MAX_HISTORIQUE:]
            messages_entree = historique_actif + [
                HumanMessage(content=question_balisee)
            ]
            index_depart = len(messages_entree)

            try:
                resultat_brut = self.agent.invoke(
                    {"messages": messages_entree},
                    config={"recursion_limit": 10},
                )
                nouveaux_messages = resultat_brut.get("messages", [])[index_depart:]
            except GraphRecursionError:
                nouveaux_messages = []
            latence = round(time.perf_counter() - debut, 3)

            # Extraction sécurisée de la réponse finale générée sur ce tour
            dernier_msg = nouveaux_messages[-1] if nouveaux_messages else None
            if isinstance(dernier_msg, AIMessage) and dernier_msg.content:
                reponse_texte = dernier_msg.content
            else:
                reponse_texte = "Désolé, je n'ai pas pu finaliser la réponse dans la limite d'étapes autorisée."

            # Association des résultats d'outils par identifiant d'appel
            resultats_par_id = {}
            for msg in nouveaux_messages:
                if getattr(msg, "type", None) == "tool":
                    try:
                        obs = (
                            json.loads(msg.content)
                            if isinstance(msg.content, str)
                            else msg.content
                        )
                    except json.JSONDecodeError:
                        obs = msg.content
                    resultats_par_id[msg.tool_call_id] = obs

            # Ajout des sources si l'outil documentaire 'repondre_source' a été utilisé
            sources_citees = []
            cles_sources_vues = set()

            # Post-traitement des appels d'outils pour sécuriser la réponse du LLM
            post_traitement = False

            for msg in nouveaux_messages:
                # Messages émis par le modèle (contenant ses appels d'outils)
                if getattr(msg, "type", None) == "ai":
                    for tc in getattr(msg, "tool_calls", []) or []:
                        # Evite les hallucinations en cas d'échec ou d'ambiguïté
                        if tc.get("name") in {
                            "chercher_produit",
                            "suggest_substitutes",
                        }:
                            obs = resultats_par_id.get(tc.get("id"))
                            if not isinstance(obs, dict):
                                continue
                            statut = obs.get("statut")

                            # Si plusieurs produits correspondent, on remplace la réponse du LLM par une liste formatée
                            if statut == "ambigu":
                                lignes = [
                                    "Plusieurs produits correspondent à votre recherche. Lequel souhaitez-vous consulter (précisez le code-barres) ?"
                                ]
                                for p in obs.get("produits", []):
                                    nom = p.get("nom", "Produit sans nom")
                                    code = p.get("code", "")
                                    marque = p.get("marque", "")
                                    bio = " — Bio" if p.get("bio") else ""
                                    info_marque = (
                                        f" — Marque : {marque}"
                                        if marque and marque != "Non renseignée"
                                        else ""
                                    )
                                    lignes.append(
                                        f"- **{nom}**{info_marque}{bio} (code-barres : {code})"
                                    )
                                reponse_texte = "\n".join(lignes)
                                sources_citees.clear()
                                post_traitement = True
                                break  # Stoppe la boucle sur les outils
                            # Si le produit n'existe pas, on impose une réponse pour éviter toute invention
                            if statut == "introuvable":
                                reponse_texte = (
                                    "Ce produit est absent du catalogue NutriScope."
                                )
                                sources_citees.clear()
                                post_traitement = True
                                break

                        # Collecte des sources documentaires : on conserve la réponse du LLM mais on prépare la bibliographie
                        if tc.get("name") == "repondre_source":
                            obs = resultats_par_id.get(tc.get("id"))
                            if isinstance(obs, dict) and obs.get("statut") == "ok":
                                for src in obs.get("sources", []):
                                    nom = src.get("source", "Document officiel")
                                    url = src.get("url", "")
                                    licence = src.get("licence", "")
                                    cle = (nom, url)
                                    # Dédoublonnage des sources avant ajout à la liste
                                    if cle not in cles_sources_vues:
                                        cles_sources_vues.add(cle)
                                        detail = f"- **{nom}**"
                                        if url:
                                            detail += f" ({url})"
                                        if licence:
                                            detail += f" — Licence : {licence}"
                                        sources_citees.append(detail)

                # Sort de la boucle externe (nouveaux_messages) si un post traitement à été fait
                if post_traitement:
                    break

            if sources_citees:
                reponse_texte += "\n\n**Sources :**\n" + "\n".join(sources_citees)

            # Enregistrement dans l'historique APRÈS l'éventuelle correction déterministe
            self.historique.extend(
                [
                    HumanMessage(content=question),
                    AIMessage(content=reponse_texte),
                ]
            )

            # Collecte des appels d'outils et du comptage de tokens
            appels_outils = []
            tokens_entree = 0
            tokens_sortie = 0

            for msg in nouveaux_messages:
                if getattr(msg, "type", None) == "ai":
                    usage = getattr(msg, "usage_metadata", None) or {}
                    tokens_entree += usage.get("input_tokens", 0)
                    tokens_sortie += usage.get("output_tokens", 0)

                    for tc in getattr(msg, "tool_calls", []) or []:
                        appels_outils.append(
                            {
                                "outil": tc.get("name"),
                                "arguments": json.dumps(
                                    tc.get("args", {}), ensure_ascii=False
                                ),
                                "resultat": resultats_par_id.get(tc.get("id")),
                            }
                        )

            # Estimation de secours si Ollama ne remonte pas les métadonnées de tokens
            if tokens_entree == 0:
                tokens_entree = len(question.split()) * 2
            if tokens_sortie == 0:
                tokens_sortie = len(reponse_texte.split()) * 2

            if self.mlflow_actif:
                mlflow.log_metrics(
                    {
                        "latence_s": latence,
                        "tokens_entree": tokens_entree,
                        "tokens_sortie": tokens_sortie,
                        "tokens_total": tokens_entree + tokens_sortie,
                        "nb_appels_outils": len(appels_outils),
                    }
                )
                mlflow.set_tags(
                    {
                        "statut_final": "succes",
                        "post_traitement_applique": str(post_traitement),
                    }
                )
                mlflow.log_dict(
                    {
                        "question": question,
                        "reponse": reponse_texte,
                        "statut": "succes",
                        "post_traitement_applique": post_traitement,
                        "appels_outils": appels_outils,
                    },
                    "echange.json",
                )

            return {
                "modele": self.model,
                "latence_s": latence,
                "tokens_entree": tokens_entree,
                "tokens_sortie": tokens_sortie,
                "appels_outils": appels_outils,
                "reponse": reponse_texte,
            }


if __name__ == "__main__":
    assistant = Assistant(CatalogueOutils())
    reponse = assistant.demander(
        "Donne-moi le Nutri-Score et les valeurs nutritionnelles de 'WILD BERRY DROPS', et explique ce qui pèse sur son score."
    )
    print(json.dumps(reponse, indent=4, ensure_ascii=False))
