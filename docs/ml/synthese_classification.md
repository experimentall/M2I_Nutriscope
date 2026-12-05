# Tableau Comparatif : Baselines vs Modèles — Classification Nutri-Score

* **Jeu de données :** `features_nutriscore_20261205.parquet` (**295 766 produits** répartis entre entraînement et test via la colonne `split`)
* **Protocole :** Validation croisée 5 plis stratifiée (`StratifiedKFold(n_splits=5, shuffle=True, random_state=42)`)

| Étape / Modèle | F1 Macro (CV 5 plis) | Accuracy Équilibrée (CV) | Accuracy Globale (CV) | Temps Ajustement |
| :--- | :---: | :---: | :---: | :---: |
| **Baseline 1 : Classe majoritaire (`most_frequent`)** | 0,1002 (+/- 0,0000) | 0,2000 (+/- 0,0000) | 0,3344 (+/- 0,0000) | — |
| **Baseline 2 : Stratifié aléatoire (`stratified`)** | 0,1997 (+/- 0,0015) | 0,1997 (+/- 0,0015) | 0,2456 (+/- 0,0015) | — |
| **Baseline 3 : Arbre de décision (`max_depth=3`)** | 0,3797 (+/- 0,0013) | 0,4325 (+/- 0,0015) | 0,5721 (+/- 0,0019) | — |
| **Baseline 4 : Arbre de décision (`max_depth=8`)** | 0,7747 (+/- 0,0039) | 0,7739 (+/- 0,0027) | 0,8195 (+/- 0,0029) | — |
| **Modèle 1 : Régression logistique multinomiale** | 0,7806 (+/- 0,0023) | 0,7795 (+/- 0,0024) | 0,8246 (+/- 0,0016) | 17,963 s |
| **Modèle 2 : Random Forest (brut)** | 0,9301 (+/- 0,0011) | 0,9276 (+/- 0,0012) | 0,9449 (+/- 0,0011) | 13,435 s |
| **Modèle 3 : Random Forest (`class_weight="balanced"`)** | **0,9303 (+/- 0,0016)** | **0,9309 (+/- 0,0014)** | **0,9439 (+/- 0,0014)** | 13,905 s |

* **Score final sur le jeu de test (`Random Forest balanced`) :** F1 Macro = **0,9367** | Accuracy Équilibrée = **0,9369** | Accuracy Globale = **0,9490**.

---
Données : Open Food Facts — **© Open Food Facts contributors — ODbL**.
