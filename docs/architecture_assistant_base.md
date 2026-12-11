# Architecture de l'assistant NutriScope

## 1. Schéma de flux actuel (Prototype outillé)

```text
[UTILISATEUR]
      │
      ▼ (Pose une question)
┌─────────────────────────────────────────────────────────────────────────┐
│ ÉTAPE 1 : Garde-fou d'entrée (verifier_requete_medicale)                │
└─────────────────────────────────────────────────────────────────────────┘
      │
      ├──► [Requête médicale détectée] ──► Enregistre dans l'historique
      │                                     └──► Retourne refus immédiat (FIN)
      │
      ▼ [Requête valide]
┌─────────────────────────────────────────────────────────────────────────┐
│ ÉTAPE 2 : Ajout à l'historique & Boucle d'agent (max_tours = 4)         │
└─────────────────────────────────────────────────────────────────────────┘
      │
      ▼
┌─────────────────────────────────────────────────────────────────────────┐
│ ÉTAPE 3 : Appel au LLM (OpenAI SDK / Ollama - qwen3:8b)                 │
│  • Paramètres : temperature=0, max_tokens=1000, reasoning_effort        │
│  • Contexte : PROMPT_SYSTEME + Historique + SCHEMA_OUTILS (2 outils)    │
└─────────────────────────────────────────────────────────────────────────┘
      │
      ├──► [Le LLM répond directement sans outil] ──► Sauvegarde & Retour (FIN)
      │
      ▼ [Le LLM demande l'exécution d'un ou plusieurs outils : tool_calls]
┌─────────────────────────────────────────────────────────────────────────┐
│ ÉTAPE 4 : Validation stricte (CatalogueOutils.executer_appel_brut)      │
│  • Vérifie le nom ("chercher_produit" ou "suggest_substitutes")         │
│  • Parse le JSON sans eval() et contrôle les clés/types/bornes (1..5)  │
└─────────────────────────────────────────────────────────────────────────┘
      │
      ├──► [Erreur de validation] ──► Renvoie {"erreur": "..."} au LLM
      │
      ▼ [Arguments valides]
┌─────────────────────────────────────────────────────────────────────────┐
│ ÉTAPE 5 : Exécution métier (CatalogueOutils & substitution.py)          │
│  • chercher_produit : recherche par code exact (prioritaire) ou nom     │
│    normalisé ; retourne statut ("introuvable", "ok", "ambigu") + fiche  │
│  • suggest_substitutes : filtre même rayon/sous-catégorie, améliore le  │
│    Nutri-Score, normalise la distance euclidienne et limite les sucres  │
└─────────────────────────────────────────────────────────────────────────┘
      │
      ▼
┌─────────────────────────────────────────────────────────────────────────┐
│ ÉTAPE 6 : Retour au LLM & Synthèse finale                               │
│  • Injecte le résultat JSON (rôle: "tool") dans l'historique            │
│  • Retourne à l'ÉTAPE 3 pour que le LLM rédige la réponse en français   │
└─────────────────────────────────────────────────────────────────────────┘
      │
      ▼ (Si boucle > 4 tours : message de repli / fallback)
[RÉPONSE FINALE + MÉTRIQUES D'AUDIT] (latence, tokens, trace des outils)
```

---

## 2. Schéma d'architecture cible (Évolution vers API et RAG)

```text
[INTERFACE UTILISATEUR / FRONTEND]
               │
               ▼ (Requêtes HTTP / JSON)
┌─────────────────────────────────────────────────────────────────────────┐
│ COUCHE API (FastAPI)                                                    │
│  • Endpoints REST (/chat, /health) & gestion des sessions               │
│  • Garde-fou d'entrée (filtrage médical déterministe)                   │
└─────────────────────────────────────────────────────────────────────────┘
               │
               ▼
┌─────────────────────────────────────────────────────────────────────────┐
│ ORCHESTRATEUR LLM (AssistantNutriScope)                                 │
│  • Routage intelligent entre les outils structurés et la base RAG       │
└──────────────┬────────────────────────────────────────┬─────────────────┘
               │ (Données produits exactes)             │ (Connaissances générales)
               ▼                                        ▼
┌──────────────────────────────┐         ┌────────────────────────────────┐
│ OUTILS DÉTERMINISTES         │         │ FUTUR MODULE RAG               │
│ • chercher_produit           │         │ • Base vectorielle (Chroma/    │
│ • suggest_substitutes        │         │   FAISS) + Embeddings          │
│ • Catalogue Parquet (OFF)    │         │ • Règles calcul Nutri-Score,   │
│                              │         │   guides ANSES / PNNS          │
└──────────────────────────────┘         └────────────────────────────────┘
```

---

## 3. Rôle des composants

### Branchés aujourd'hui
1. **Garde-fou d'entrée (`src/assistant_base/garde_fous.py`)** : Normalise le texte (minuscules, sans accents) et intercepte en amont par expression régulière les requêtes médicales évidentes (ex. *diabète, traitement, maladie, ordonnance*) avant même d'appeler le LLM, complété par une consigne système stricte pour les demandes hors alimentation.
2. **Orchestrateur (`src/assistant_base/assistant.py`)** : Gère l'historique de conversation, injecte la description des outils (`SCHEMA_OUTILS`) et exécute la boucle d'appel d'outils avec un plafond strict (`max_tours=4`) pour éviter toute boucle infinie.
3. **Validateur d'arguments (`src/assistant_base/outils.py`)** : Traite toute demande du LLM comme une entrée non fiable. Vérifie que le nom de l'outil est autorisé (`chercher_produit` ou `suggest_substitutes`), parse le JSON de manière sécurisée, contrôle les types et les bornes (`1 <= limite <= 5` et `1 <= k <= 5`) et rejette tout argument inconnu en renvoyant `{"erreur": "..."}`.
4. **Outil `chercher_produit` (`src/assistant_base/outils.py`)** : Interroge le catalogue réel (normalisation sans casse ni accents), applique la priorité du `code` sur le `nom`, gère les valeurs manquantes (`null` et jamais `0`) et signale les ambiguïtés (`statut == "ambigu"`).
5. **Moteur de recommandation `suggest_substitutes` (`src/assistant_base/substitution.py`)** : Nettoie le catalogue Parquet, impute les valeurs manquantes par médiane de sous-catégorie, filtre les produits du même rayon et de la même sous-catégorie ayant un Nutri-Score strictement meilleur, les classe par distance euclidienne normalisée (`MAX_DISTANCE = 3.95`) et exclut les produits dépassant +10 % de sucres par rapport à la référence.

### Prévus dans l'architecture cible
6. **Module RAG (Retrieval-Augmented Generation)** : Permettra d'enrichir les réponses de l'assistant avec des documents officiels non structurés (méthodologie officielle de calcul du Nutri-Score, repères nutritionnels publics) sans modifier le catalogue produits.
7. **Couche API REST (FastAPI)** : Exposera l'assistant sous forme de service web standardisé pour connecter une interface utilisateur (application mobile ou web).

*Données produits issues d'Open Food Facts (licence ODbL).*
