# Synthèse EDA de Référence — Périmètre NutriScope France

## 1. Volumétrie et Périmètre Retenu
* **Source :** Export CSV Open Food Facts filtré sur le marché français (`countries_tags` contenant `en:france`) et les **5 rayons majeurs** (`Sugary snacks`, `Fish Meat Eggs`, `Cereals and potatoes`, `Milk and dairy products`, `Beverages`).
* **Nettoyage minimal appliqué :** Suppression de 10 doublons sur `code`, filtrage de 375 nutriments hors bornes `[0, 100 g]` et de 294 énergies implausibles `> 900 kcal/100 g` (sur 386 465 lignes brutes).
* **Dataset exploitable :** **385 786 produits uniques** retenus après nettoyage.

---

## 2. Distributions des Nutriments Clés par Rayon
* **Asymétrie marquée des distributions :** Les sucres (asymétrie = 1,58) et le sel (asymétrie = 17,82) présentent une forte asymétrie positive tirant la moyenne vers le haut (15,28 g vs 3,90 g de médiane pour les sucres ; 0,87 g vs 0,31 g pour le sel). La **médiane** et la **MAD** sont retenues comme métriques de référence.
* **Signature nutritionnelle par filière :**
  * *Sugary snacks* (117 570 produits) concentre les apports les plus élevés en énergie (médiane = 422,0 kcal/100 g) et en sucres (médiane = 40,0 g pour les grades E).
  * *Fish Meat Eggs* (100 452 produits) et *Cereals and potatoes* (57 202 produits) dominent les apports en sel.
  * *Beverages* (46 318 produits) affiche une densité calorique très faible (médiane = 38,25 kcal/100 g), imposant un traitement séparé.
* **Liaison Rayon / Nutri-Score :** Le coefficient **V de Cramér (0,330)** confirme une association structurelle forte entre le rayon et la note Nutri-Score.

---

## 3. Qualité des Données, Complétude et Anomalies
* **Complétude hétérogène :** Les rayons retenus affichent entre **77,4 %** (*Fish Meat Eggs*) et **83,2 %** (*Cereals and potatoes* et *Milk and dairy products*) de fiches complètes sur les 7 nutriments clés. Les enseignes/marques Leader Price (92,3 %), Casino (92,3 %), Nestlé (92,3 %), Cora (88,4 %) et U (86,0 %) dépassent 85 % de complétude, tandis que Carrefour (57,0 %) et Auchan (51,7 %) restent en retrait.
* **Anomalies résiduelles identifiées :**
  * *Incohérences thermodynamiques :* **4 119 produits** présentent un écart supérieur à 150 kcal entre l'énergie déclarée et l'énergie théorique d'Atwater, et **616 produits** affichent une énergie nulle malgré la présence de macronutriments.
  * *Incohérences d'unités et de bornes :* **997 produits** violent la relation `Sel = 2.5 * Sodium`, **420 produits** déclarent `Sucres > Glucides` et **251 produits** déclarent `Acides gras saturés > Lipides`.
  * *Extrêmes et erreurs de catégorisation :* L'analyse par Z-score robuste (MAD) isole dans *Beverages* des erreurs d'unités mg/g (eaux de source à 87,5 g de sel/100 g) ainsi que des condiments/sels mal classés dans les boissons (gros sel à 98 g, Fondor à 59,4 g).

---

## 4. Signaux Clés pour la Modélisation (TP 14) et la Substitution
1. **Suppression de la colinéarité :** `sodium_100g` est corrélé à **0,999** (Spearman) avec `salt_100g` et sera écarté des variables d'entrée du modèle (tout en surveillant la corrélation de **0,931** entre `fat_100g` et `saturated-fat_100g`).
2. **Obligation de stratifier par rayon (`pnns_groups_1`) :** Un modèle linéaire global est inadapté en raison du **paradoxe de Simpson** observé sur *Milk and dairy products* (où la corrélation sucre/score globale du rayon s'inverse à **-0,268** car les fromages ont un score médian dégradé de 14,0 sans sucre, contrairement aux desserts lactés sucrés à 5,0).
3. **Validation par ACP :** Les deux premières composantes principales expliquent **54,7 % de la variance** et l'axe PC1 sépare nettement le gradient des grades Nutri-Score de A à E.
4. **Règles de nettoyage à intégrer au pipeline :** Filtrer les fiches incomplètes sur les 7 nutriments clés, écarter les écarts Atwater `> 150 kcal` et les incohérences logiques (`Sucres > Glucides`), plafonner le sel à `2 g/100 g` pour *Beverages* et à `15 g/100 g` pour *Fish Meat Eggs*.
