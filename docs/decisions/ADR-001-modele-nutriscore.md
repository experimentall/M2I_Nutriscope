# ADR-001 : Modèle retenu pour la prédiction du Nutri-Score

## Contexte

L'application doit prédire automatiquement le grade Nutri-Score (5 classes : A, B, C, D, E) d'un produit alimentaire à partir de ses valeurs nutritionnelles pour 100 g, de son niveau de transformation (NOVA, additifs) et de ses catégories PNNS. 

Sept modèles issus de trois familles (linéaire, bagging, gradient boosting) ont été comparés à conditions strictement égales sur le jeu de données complet (`features_nutriscore_20261207.parquet`) : même pipeline de prétraitement (ratios nutritionnels et écart calorique d'Atwater), mêmes 5 plis de validation croisée stratifiée et même jeu de test final (59 151 produits). Le modèle déployé doit maximiser le score F1 Macro tout en conservant une empreinte mémoire réduite (< 50 Mo) et une latence d'inférence inférieure à 1 ms par produit.

## Options considérées

| Option | F1 Macro (Test) | Coût (Taille / Latence / Fit) | Autre critère |
| :--- | :--- | :--- | :--- |
| Régression logistique | `0.7816` | `0.01 Mo` / `0.0013 ms` / `9.16 s` | Sous-apprentissage sévère (linéaire), incapable de capturer les seuils du barème. |
| Random Forest (défaut) | `0.9360` | `414.92 Mo` / `0.0051 ms` / `7.17 s` | Trop lourd sur disque (> 400 Mo) pour un déploiement léger. |
| HistGradientBoosting (défaut) | `0.9195` | `0.92 Mo` / `0.0065 ms` / `6.87 s` | Performance en retrait par rapport aux autres algorithmes de boosting. |
| XGBoost (défaut) | `0.9435` | `2.11 Mo` / `0.0035 ms` / `6.92 s` | Très bon équilibre natif, excellente rapidité d'inférence. |
| CatBoost (défaut) | `0.9448` | `3.04 Mo` / `0.0030 ms` / `58.35 s` | Temps d'entraînement 8 à 13 fois plus long que ses concurrents. |
| LightGBM (défaut) | `0.9340` | `1.68 Mo` / `0.0078 ms` / `4.49 s` | Entraînement le plus rapide, base idéale pour l'optimisation. |
| **LightGBM (réglé Optuna)** | **`0.9532`** | **`17.24 Mo` / `0.0293 ms` / `17.93 s`** | **Meilleur score global, gain statistiquement significatif (+0.0255 en CV).** |

## Décision

Nous retenons **LightGBM avec les hyperparamètres optimisés par Optuna** (`n_estimators=315`, `max_depth=11`, `num_leaves=105`, `learning_rate=0.0873`, `min_child_samples=14`).

## Conséquences

* **Gain de performance significatif :** Le F1 Macro en validation croisée progresse de `+0.0255` par rapport au modèle par défaut (`0.9561` contre `0.9306`), un écart supérieur à 15 fois l'écart-type (`0.0010`), permettant de surpasser XGBoost et CatBoost sur le jeu de test (`0.9532` F1 Macro et `96.46 %` d'Accuracy).
* **Contraintes d'infrastructure respectées :** Le pipeline sérialisé pèse **17.24 Mo** (contre 414.92 Mo pour Random Forest) et prédit un produit en **0.0293 ms** (plus de 34 000 produits par seconde), ce qui autorise une intégration directe dans une API sans matériel spécialisé.
* **Compromis acceptés :** L'optimisation augmente la taille du fichier modèle par 10 (`1.68 Mo` à `17.24 Mo`) et multiplie le temps d'entraînement complet par 4 (`4.49 s` à `17.93 s`), ce qui reste négligeable pour des réentraînements périodiques. La maintenance nécessite de conserver la dépendance `lightgbm` dans l'environnement de production.

## Ce qui déclencherait une révision

* Si le **F1 Macro** de LightGBM en production ou sur un nouveau jeu de validation chute sous celui de **XGBoost** de plus de deux écarts-types (`> 0.0020`) sur trois évaluations consécutives.
* Si une nouvelle contrainte d'embarquement (ex. exécution côté client/mobile) impose une taille de modèle strictement inférieure à **5 Mo**, auquel cas **XGBoost par défaut** (`2.11 Mo`, F1 Macro `0.9435`) deviendrait l'option retenue.
* Si l'algorithme officiel du Nutri-Score évolue (ex. intégration de nouvelles règles sur les édulcorants ou la viande rouge), imposant un réentraînement complet et une réévaluation des familles de modèles.
