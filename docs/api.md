# Contrat de l'API API Nutriscope — version 0.1.0

Généré par `scripts/generate_api_docs.py` depuis `/openapi.json` : **Swagger fait foi**. Ce fichier n'est qu'une vue lisible.

| Méthode | Route | Résumé | Codes de réponse | Accès |
|---|---|---|---|---|
| `GET` | `/api/v1/health` | Vérifier l'état de santé de l'API | 200 | public |
| `POST` | `/api/v1/auth/login` | Authentifier un utilisateur et obtenir un token JWT | 200, 401, 422 | public |
| `GET` | `/api/v1/produits/{code}` | Consulter la fiche d'un produit | 200, 401, 404, 422 | jeton |
| `GET` | `/api/v1/produits/{code}/score` | Consulter le Nutri-Score d'un produit | 200, 401, 404, 422 | jeton |
| `GET` | `/api/v1/produits/{code}/substituts` | Suggérer des alternatives plus saines | 200, 401, 404, 422 | jeton |
| `POST` | `/api/v1/produits/scanner` | Scanner une étiquette produit ou un tableau nutritionnel | 200, 401, 422 | jeton |
| `POST` | `/api/v1/assistant` | Interroger l'assistant nutritionnel NutriScope | 200, 401, 422, 503 | jeton |

## Schémas (DTO)

- **AssistantRequest** : `question`
- **AssistantResponse** : `reponse`
- **Body_login_api_v1_auth_login_post** : `grant_type` (facultatif), `username`, `password`, `scope` (facultatif), `client_id` (facultatif), `client_secret` (facultatif)
- **Body_post_produit_scanner_api_v1_produits_scanner_post** : `file`
- **ErrorResponse** : `detail`
- **HealthResponse** : `status` (facultatif)
- **ProduitResponse** : `code`, `nom`, `marque` (facultatif), `rayon`, `nutriscore` (facultatif), `bio` (facultatif), `incomplet` (facultatif), `valeurs_100g` (facultatif)
- **ScanMesures** : `modele`, `latence_s`, `tokens_entree` (facultatif), `tokens_sortie` (facultatif)
- **ScanResponse** : `statut`, `identifiant`, `est_code_barres` (facultatif), `fiche_catalogue` (facultatif), `nutriments` (facultatif), `prediction_nutriscore` (facultatif), `mesures`
- **ScoreResponse** : `code`, `nom`, `marque` (facultatif), `rayon`, `nutriscore` (facultatif), `bio` (facultatif)
- **SubstitutResponse** : `code`, `nom`, `marque` (facultatif), `rayon`, `nutriscore` (facultatif), `bio` (facultatif), `incomplet` (facultatif), `valeurs_100g` (facultatif)
- **TokenResponse** : `access_token`, `token_type` (facultatif)
