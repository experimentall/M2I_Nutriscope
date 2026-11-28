# ADR-002 : Pertinence du Fine-Tuning pour l'assistant NutriScope

* **Statut** : Rejeté (Pas de fine-tuning retenu)
* **Date** : 26 novembre 2026
* **Projet** : NutriScope (Assistant nutritionnel basé sur le catalogue Open Food Facts)

---

## 1. Contexte et problématique

L'assistant **NutriScope** doit répondre aux questions nutritionnelles des utilisateurs en s'appuyant sur un catalogue alimentaire local (Open Food Facts) et sur des règles officielles (Nutri-Score, recommandations de consommation), tout en appliquant des garde-fous de sécurité (refus des conseils médicaux, absence d'hallucination).

L'architecture actuelle repose sur :
* **Modèle de référence** : `qwen3:8b` servi en local via Ollama (`temperature=0`).
* **Accès aux données** : Appels d'outils (`chercher_produit`, `suggest_substitutes`) et recherche documentaire RAG (`repondre_source`).
* **Sécurisation** : Garde-fou d'entrée (`verifier_requete_medicale`) et post-traitement sur les cas ambigus ou introuvables.

La question posée est : **faut-il fine-tuner (via LoRA / QLoRA) un modèle pour NutriScope, ou conserver l'architecture actuelle (Prompt + Outils + RAG) ?**

---

## 2. Analyse selon la grille de décision du cours

Conformément aux principes d'ingénierie LLM étudiés, le fine-tuning modifie les **poids** (réflexes et comportement) mais ne permet ni d'apprendre des **faits** fiables ni de les mettre à jour.

| Critère d'évaluation | Besoin de NutriScope | Réponse technique adaptée | Le fine-tuning est-il pertinent ? |
| :--- | :--- | :--- | :--- |
| **Connaissances factuelles** | Valeurs nutritionnelles exactes (kcal, sucres, sel...), codes-barres, Nutri-Score, règles officielles évolutives. | **Outils + RAG** (`chercher_produit`, `repondre_source`). | **Non (à proscrire)** : un fait appris par entraînement est retenu de façon floue (hallucinations) et oblige à tout réentraîner à chaque mise à jour du catalogue ou du calcul Nutri-Score. |
| **Respect du format de sortie** | En-tête produit strict + 7 lignes nutritionnelles exactes + liste en cas d'ambiguïté. | **Prompt structuré (`PROMPT_SYSTEME`) + Post-traitement Python**. | **Non** : le prompt en 3 étapes couplé au court-circuit garantit déjà 100 % de conformité sur les cas critiques sans coût d'entraînement. |
| **Périmètre et sécurité** | Blocage des requêtes médicales et résistance aux injections de prompt. | **Garde-fou** en amont + consignes de filtrage. | **Non** : un filtre est instantané (0 token, latence quasi nulle) et infaillible, contrairement à un comportement probabiliste appris. |
| **Volume de données étiquetées** | Nécessite des centaines à milliers d'exemples réels validés (et un jeu de test séparé sans fuite). | Jeu de test manuel restreint (scénarios de validation). | **Non** : aucun historique de plusieurs milliers de conversations réelles étiquetées n'est disponible à ce jour. |
| **Contrainte matérielle / latence** | Exécution locale sur poste / serveur avec `qwen3:8b` quantifié (`Q4_K_M`, ~5,2 Go). | Ollama local avec suivi de latence et tokens via MLflow. | **Non** : `qwen3:8b` répond déjà aux exigences de qualité et de débit sans nécessiter de basculer sur un micro-modèle (type `0.6B`). |

---

## 3. Options envisagées

1. **Option A — Architecture actuelle (Retenue) : `qwen3:8b` + Prompt Système + Outils + RAG + Post-traitement**
   * *Avantages* : Zéro hallucination sur les chiffres du catalogue, mise à jour instantanée des produits et des règles officielles, maintenance simple, traçabilité complète via MLflow.
   * *Inconvénients* : Prompt système long (~600 tokens) envoyé à chaque tour de conversation, débit dépendant de la taille du modèle 8B (~37 tokens/s sur GPU/Apple Silicon).

2. **Option B — Fine-tuning LoRA/QLoRA sur `Qwen3-0.6B` (Rejetée)**
   * *Avantages* : Débit très élevé (~220 à 280 tokens/s) et empreinte mémoire réduite (~0,4 Go en GGUF `Q4_K_M`).
   * *Inconvénients* : Risque élevé de perte de précision sur l'appel simultané de plusieurs outils (*tool calling* complexe) et sur le raisonnement comparatif entre deux produits ; coût élevé de création et de contrôle qualité d'un jeu de données synthétique/réel sans fuite.

3. **Option C — Création d'un `Modelfile` Ollama dédié (`nutriscope-8b`) (Amélioration légère recommandée)**
   * *Principe* : Sans entraîner les poids, figer `PROMPT_SYSTEME` et `PARAMETER temperature 0` directement dans un `Modelfile` Ollama (`FROM qwen3:8b`) afin d'alléger le code applicatif.

---

## 4. Décision

**Nous décidons de ne pas procéder au fine-tuning pour NutriScope.** 

L'architecture actuelle reposant sur l'orchestration d'outils (`LangChain`), le RAG documentaire et les garde-fous répond pleinement au cahier des charges. *on ne fine-tune pas un modèle pour apprendre des faits, tant que le prompt et les outils suffisent*.

---

## 5. Conséquences et conditions de remise en cause

* **Actions immédiates** :
  * Poursuivre l'évaluation quantitative des performances (taux de réussite, latence, consommation de tokens) via la campagne de tests automatisés instrumentée avec **MLflow**.
  * Envisager l'encapsulation du `PROMPT_SYSTEME` dans un `Modelfile` Ollama si l'assistant doit être exposé directement via l'API Ollama à d'autres clients.
* **Conditions qui feraient reconsidérer cette décision** :
  1. **Contrainte matérielle stricte** : obligation de déployer NutriScope sur un serveur embarqué sans GPU disposant de moins de 2 Go de RAM (imposant un modèle ≤ 1B paramètres incapable de suivre le prompt complexe sans entraînement LoRA).
  2. **Charge et latence critique** : besoin de traiter des centaines de requêtes par minute où le coût en tokens d'entrée du prompt système et la latence d'un modèle 8B deviendraient bloquants.
  3. **Disponibilité des données** : constitution d'un historique vérifié d'au moins **500 à 1 000 conversations réelles** validées par des experts nutritionnels (après anonymisation RGPD).
