# Note : Ce que le modèle Nutri-Score sait et ne sait pas faire

## 1. Ce que le modèle sait faire

* **Performance globale de référence :** Sur le jeu de test complet (`59 151` produits issus de `features_nutriscore_20261207.parquet`), le modèle atteint un **F1 Macro de `0.9532`** et une **Accuracy globale de `96.46 %`** (`57 047` prédictions exactes).
* **Structure et gravité des erreurs :** Lorsque le modèle se trompe (`2 104` produits, soit `3.54 %` du jeu de test), **`84.22 %` des erreurs (`1 772` produits) se limitent à un seul cran d'écart** (ex. B prédit C, ou D prédit E). En cumulant les prédictions exactes et celles à 1 cran d'écart, le modèle situe le produit dans le bon voisinage nutritionnel dans **`99.44 %` des cas** (`58 819` produits sur `59 151`).
* **Erreurs extrêmes marginales :** Les inversions complètes entre les extrêmes (écart de 4 crans entre A et E) ne représentent que **`25` produits (`0.04 %` du jeu de test)** et correspondent principalement à des anomalies de saisie dans la base Open Food Facts (ex. sablés ou glaces déclarés en A, ou escalope de dinde déclarée en E).

## 2. Les cas difficiles

* **Les frontières centrales (B/C et D/E) :** L'analyse des matrices de confusion et des probabilités prédites montre que les hésitations se concentrent sur les classes adjacentes **B/C** et **D/E**. Les classes extrêmes (**A** et **E**) sont nettement mieux isolées.
* **Produits à profil nutritionnel mixte :** Les produits cumulant des apports pénalisants (énergie, graisses saturées ou sel) et des apports favorables (protéines, fibres) se situent numériquement près des seuils de bascule du barème officiel (ex. *Rhubarb & Vanilla Cheesecake* à la frontière D/E).
* **Données optionnelles manquantes (`NaN`) :** Les variables `fiber_100g` et `fruits-vegetables-legumes_100g` sont fréquemment absentes dans Open Food Facts. Or, ces deux variables apportent des points positifs qui compensent les points négatifs (sucre, graisses) dans le calcul officiel. Leur imputation par la médiane provoque des décalages d'un cran (ex. *Yaourt chèvre fermier myrtille* prédit B au lieu de C).
* **Règles métier spécifiques non encodées :** Le barème officiel applique des grilles de calcul dérogatoires pour certaines familles (boissons, matières grasses ajoutées, fromages, fruits à coque). Bien que la catégorie PNNS aide le modèle, les sous-cas spécifiques génèrent des hésitations à la frontière B/C (ex. boisson végétale *Alpro Coco*).

## 3. Les zones les moins bien couvertes

L'évaluation par rayon (`pnns_groups_1`) sur le jeu de test met en évidence des écarts de performance liés aux règles de calcul et à l'hétérogénéité des catégories :

* **`Beverages` (effectif test = `5 655`, F1 Macro = `0.8611`) :** C'est le rayon le moins performant (`-0.0921` par rapport à la moyenne globale). Le Nutri-Score applique aux boissons une grille beaucoup plus stricte sur les sucres et l'énergie dès quelques grammes pour 100 ml, et l'absence de variable indiquant la présence d'édulcorants complique la séparation des classes B, C et D.
* **`Sugary snacks` (effectif test = `18 279`, F1 Macro = `0.9048`) :** Rayon le plus volumineux du jeu de test, il concentre de nombreuses confusions entre D et E en raison de la forte densité calorique et de l'absence fréquente du taux de fibres.
* **Rayons très bien couverts :** À l'inverse, `Fish Meat Eggs` (effectif = `15 515`, **F1 Macro = `0.9651`**) et `Milk and dairy products` (effectif = `10 581`, **F1 Macro = `0.9425`**) atteignent d'excellents scores grâce à des profils nutritionnels (protéines, lipides, sel) bien discriminés.
* **Catégories hors périmètre (boissons alcoolisées, eaux, aliments pour nourrissons) :** Ces segments sont absents ou sous-représentés dans le jeu d'évaluation et relèvent de réglementations spécifiques où le Nutri-Score standard ne s'applique pas.

## 4. Quand ne pas faire confiance au modèle

Les règles suivantes doivent être implémentées directement dans le code applicatif en amont et en aval de l'appel à `pipeline.predict_proba()` :

1. **Incohérence calorique manifeste (erreur de saisie source) :**
   * **Condition :** `abs(energy_kcal_error) > 100` (écart supérieur à 100 kcal entre l'énergie déclarée `energy-kcal_100g` et l'énergie théorique calculée par la formule d'Atwater : $4 \times \text{protéines} + 4 \times \text{glucides} + 9 \times \text{lipides} + 2 \times \text{fibres}$) ou `energy-kcal_100g > 900`.
   * **Action :** **Bloquer la prédiction** et signaler une anomalie sur les valeurs nutritionnelles (ex. cas du *Thé noir litchi* déclaré à 697 kcal et 60 g de graisses saturées).

2. **Prédiction incertaine à la frontière entre deux grades :**
   * **Condition :** Écart entre les deux probabilités les plus élevées inférieur à `0.15` (`p_top1 - p_top2 < 0.15`) ou confiance maximale inférieure à `0.60` (`max(proba) < 0.60`).
   * **Action :** **Afficher un avertissement d'incertitude** à l'utilisateur en mentionnant les deux grades les plus probables (ex. « Note estimée : B ou C »).

3. **Absence des variables nutritionnelles de base :**
   * **Condition :** Au moins une des 7 variables nutritionnelles obligatoires (`energy-kcal_100g`, `fat_100g`, `saturated-fat_100g`, `carbohydrates_100g`, `sugars_100g`, `proteins_100g`, `salt_100g`) est manquante (`NaN`).
   * **Action :** **Ne pas afficher de prédiction** (l'imputation par la médiane fausse le calcul réglementaire) et inviter l'utilisateur à compléter le tableau nutritionnel.

4. **Rayon des boissons avec données optionnelles manquantes :**
   * **Condition :** `pnns_groups_1 == 'Beverages'` ET (`fruits-vegetables-legumes_100g` est `NaN` OU `p_top1 < 0.80`).
   * **Action :** **Marquer la prédiction comme indicative** en raison de la sensibilité élevée de la grille boissons (F1 Macro de `0.8611` sur ce segment).

5. **Produits hors périmètre réglementaire :**
   * **Condition :** `pnns_groups_1` inconnu ou appartenant aux boissons alcoolisées (`Alcoholic beverages`).
   * **Action :** **S'abstenir de prédire** et indiquer que le produit n'est pas éligible au calcul standard du Nutri-Score.
