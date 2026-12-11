# Architecture de l'assistant NutriScope (LangChain & RAG)

## 1. Schéma de flux actuel (Assistant multi-tours orchestré)

```text
[UTILISATEUR]
      │
      ▼ (Pose une question)
┌─────────────────────────────────────────────────────────────────────────┐
│ ÉTAPE 1 : Garde-fou d'entrée & Suivi (verifier_requete_medicale / MLflow)│
└─────────────────────────────────────────────────────────────────────────┘
      │
      ├──► [Requête médicale détectée] ──► Enregistre dans l'historique & MLflow
      │                                     └──► Retourne refus immédiat (FIN)
      │
      ▼ [Requête valide]
┌─────────────────────────────────────────────────────────────────────────┐
│ ÉTAPE 2 : Fenêtre d'historique & Agent LangGraph (recursion_limit = 10) │
│  • Mémoire courte : conserve les 3 derniers échanges (MAX_HISTORIQUE=6) │
└─────────────────────────────────────────────────────────────────────────┘
      │
      ▼
┌─────────────────────────────────────────────────────────────────────────┐
│ ÉTAPE 3 : Appel au LLM (ChatOllama / ChatOpenAI - qwen3:8b)             │
│  • Paramètres : temperature=0, num_predict=1000                         │
│  • Contexte : PROMPT_SYSTEME + Historique actif + 3 outils LangChain    │
└─────────────────────────────────────────────────────────────────────────┘
      │
      ├──► [Le LLM répond directement sans outil] ──► Sauvegarde & Retour (FIN)
      │
      ▼ [Le LLM demande l'exécution d'un ou plusieurs outils : tool_calls]
┌─────────────────────────────────────────────────────────────────────────┐
│ ÉTAPE 4 : Exécution des outils métier & documentaires (outils.py)       │
│  • chercher_produit : recherche par code exact (prioritaire) ou nom     │
│    normalisé ; retourne statut ("introuvable", "ok", "ambigu") + fiche  │
│  • suggest_substitutes : filtre rayon/sous-catégorie, option prefer_bio,│
│    améliore le Nutri-Score, distance euclidienne et limite les sucres    │
│  • repondre_source : interroge ChromaDB via LlamaIndex (top_k=5,        │
│    SEUIL_SCORE=0.35, filtre type="document_officiel")                   │
└─────────────────────────────────────────────────────────────────────────┘
      │
      ▼
┌─────────────────────────────────────────────────────────────────────────┐
│ ÉTAPE 5 : Retour au LLM & Post-traitement déterministe (assistant.py)   │
│  • Le LLM synthétise les résultats JSON des outils (étape 3)            │
│  • Sécurisation : impose le formatage si statut=="ambigu"/"introuvable" │
│  • Bibliographie : ajoute automatiquement les sources et licences RAG   │
└─────────────────────────────────────────────────────────────────────────┘
      │
      ▼ (Si boucle > recursion_limit : message de repli / fallback)
[RÉPONSE FINALE + MÉTRIQUES & TRACES MLFLOW] (latence, tokens, trace outils)
```

---

## 2. Schéma d'architecture cible (Évolution vers API et interface web)

```text
[INTERFACE UTILISATEUR / FRONTEND]
               │
               ▼ (Requêtes HTTP / JSON + ID de session)
┌─────────────────────────────────────────────────────────────────────────┐
│ COUCHE API (FastAPI)                                                    │
│  • Endpoints REST (/chat, /reset, /health) & gestion multi-utilisateurs │
│  • Garde-fou d'entrée (filtrage médical déterministe)                   │
└─────────────────────────────────────────────────────────────────────────┘
               │
               ▼
┌─────────────────────────────────────────────────────────────────────────┐
│ ORCHESTRATEUR MULTI-TOURS (Assistant - LangChain / LangGraph)           │
│  • Mémoire courte par session & routage multi-outils                    │
└──────────────┬────────────────────────────────────────┬─────────────────┘
               │ (Données produits exactes)             │ (Connaissances officielles)
               ▼                                        ▼
┌──────────────────────────────┐         ┌────────────────────────────────┐
│ OUTILS DÉTERMINISTES         │         │ MODULE RAG (LlamaIndex/Chroma) │
│ • chercher_produit           │         │ • Base vectorielle ChromaDB    │
│ • suggest_substitutes        │         │ • Embeddings qwen3-embedding   │
│ • Catalogue Parquet (OFF)    │         │ • Guides PNNS & Nutri-Score    │
└──────────────────────────────┘         └────────────────────────────────┘
```

---

## 3. Rôle des composants

### Branchés aujourd'hui
1. **Garde-fou d'entrée (`src/assistant_langchain/garde_fous.py`)** : Normalise le texte (minuscules, sans accents) et intercepte en amont par expression régulière les requêtes médicales évidentes (ex. *diabète, traitement, maladie, ordonnance*) avant même d'appeler le LLM, complété par une consigne système stricte pour les demandes hors alimentation.
2. **Orchestrateur multi-tours (`src/assistant_langchain/assistant.py`)** : Gère la mémoire courte via une fenêtre glissante (`MAX_HISTORIQUE = 6`, soit 3 échanges complets), pilote l'agent LangChain (`create_agent`) avec un plafond de récursion (`recursion_limit = 10`) et applique un post-traitement déterministe sur les cas ambigus ou introuvables ainsi que sur l'ajout des citations documentaires.
3. **Outil `chercher_produit` (`src/assistant_langchain/outils.py`)** : Interroge le catalogue réel (normalisation sans casse ni accents), extrait automatiquement les codes-barres glissés dans le nom, applique la priorité du `code` sur le `nom`, gère les valeurs manquantes (`null` et jamais `0`) et signale les ambiguïtés (`statut == "ambigu"`).
4. **Moteur de recommandation `suggest_substitutes` (`src/assistant_langchain/substitution.py` & `outils.py`)** : Nettoie le catalogue Parquet, impute les valeurs manquantes par médiane de sous-catégorie, filtre les produits du même rayon et de la même sous-catégorie ayant un Nutri-Score strictement meilleur, gère la préférence biologique (`prefer_bio`), classe par distance euclidienne normalisée (`MAX_DISTANCE = 3.95`) et exclut les produits plus sucrés que la référence.
5. **Indexation et outil RAG `repondre_source` (`src/assistant_langchain/indexer.py` & `outils.py`)** : Découpe les documents officiels avec chevauchement (`SentenceSplitter`, taille 1000, chevauchement 200), vectorise avec `qwen3-embedding:0.6b` dans ChromaDB et filtre les résultats documentaires (`TOP_K = 5`, `SEUIL_SCORE = 0.35`) pour restituer les passages sourcés et leurs licences.
6. **Journalisation et observabilité (`src/assistant_langchain/assistant.py`)** : Enregistre chaque échange dans MLflow (`MLFLOW_ENABLED`) avec la latence, le nombre de tokens en entrée/sortie, les outils appelés, le statut final et la trace complète au format JSON.

### Prévus dans l'architecture cible
7. **Couche API REST (FastAPI)** : Exposera l'assistant sous forme de service web standardisé en isolant l'historique de conversation par identifiant de session utilisateur pour connecter une interface web ou mobile.

*Données produits issues d'Open Food Facts (licence ODbL) et documents nutritionnels publics (Santé publique France, Santé.fr, Vie publique).*
