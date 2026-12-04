# Mesure de latence par route — API NutriScope

*Généré le 2026-12-03 15:57:43 sur `http://127.0.0.1:8000/api/v1`.*

| Méthode | Route | Appels | Min (ms) | Moyenne (ms) | Max (ms) | Diagnostic production |
| :--- | :--- | :---: | :---: | :---: | :---: | :--- |
| `GET` | `/health` | 10 | 1.9 | **4.1** | 17.2 | Rapide |
| `POST` | `/auth/login` | 5 | 2.4 | **2.7** | 3.1 | Rapide |
| `GET` | `/produits/34315743` | 10 | 6.6 | **7.5** | 9.2 | Rapide |
| `GET` | `/produits/34315743/score` | 10 | 6.7 | **7.5** | 9.0 | Rapide |
| `GET` | `/produits/34315743/substituts` | 5 | 84.2 | **94.0** | 107.6 | Rapide |
| `POST` | `/assistant` | 3 | 5268.8 | **5381.3** | 5580.5 | Critique (inférence LLM — streaming SSE / file asynchrone recommandé) |
