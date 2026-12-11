# Synthèse de l'évaluation RAG

## Tableau avant / après (30 questions)
| Configuration | Hit Rate moyen (%) | MRR moyen |
| :--- | :---: | :---: |
| 0. Base (k_fiches=2, k_docs=2) | 91.67 | 0.805 |
| 1. Itération 1 (k_fiches=4, k_docs=3) | 95.00 | 0.778 |
| 2. Itération 2 (k_fiches=4, k_docs=5 + reranking) | 100.00 | 0.906 |

## Score global des réponses
- **Score total** : 60.0 / 60
- **Enseignement principal** : Le passage à `k_docs=5` assure un Hit Rate de 100 % et le reranking lexical fait progresser le MRR à 0,906.
