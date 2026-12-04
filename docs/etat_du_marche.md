---
marp: true
theme: default
paginate: true
backgroundColor: #ffffff
color: #1f2937
style: |
  section {
    font-family: 'Segoe UI', Roboto, Helvetica, Arial, sans-serif;
    padding: 36px 48px;
  }
  h1 {
    color: #1f4e78;
    font-size: 1.55em;
    margin-bottom: 0.3em;
  }
  h2 {
    color: #1f4e78;
    font-size: 1.3em;
    border-bottom: 2px solid #e5e7eb;
    padding-bottom: 8px;
    margin-bottom: 18px;
  }
  .lead {
    background-color: #f0f4f8;
    border-left: 5px solid #1f4e78;
    padding: 14px 18px;
    border-radius: 4px;
    font-size: 0.95em;
  }
  .accent {
    color: #d95f02;
    font-weight: bold;
  }
  img {
    display: block;
    margin: 0 auto;
    max-height: 410px;
  }
---

<!-- _class: lead -->
# NutriScope : État du marché alimentaire français
### Exploration de 385 786 produits du catalogue Open Food Facts

<br>

* **Périmètre analysé :** Marché français (`en:france`), **5 rayons majeurs** du quotidien.
* **Objectif :** Comprendre la structure nutritionnelle du marché et fiabiliser les données avant la mise en place du moteur de recommandation.
* **Restitution Direction**

---

## Plus de 80 % des snacks sucrés sont notés D ou E

![w:820](slides_figures/01_nutriscore_par_rayon.png)

* **Fort potentiel d'amélioration :** Dans les *Snacks sucrés*, <span class="accent">8 consommateurs sur 10</span> font face à un produit mal noté (D ou E).
* **Contraste par rayon :** Les *Céréales et féculents* offrent majoritairement des alternatives saines (A ou B).

---

## Les snacks sucrés concentrent 35 g de sucres médians

![w:820](slides_figures/02_sucres_par_rayon.png)

* **Marqueur des produits plaisir :** La médiane des sucres atteint <span class="accent">35,0 g / 100 g</span> dans les snacks sucrés, soit **7 fois plus** que dans tous les autres rayons.
* **Asymétrie forte :** La médiane s'impose face à la moyenne pour éviter la distorsion liée aux produits extrêmes.

---

## Viandes, poissons et céréales concentrent le sel

![w:820](slides_figures/03_sel_par_rayon.png)

* **Signature nutritionnelle distincte :** Le sel domine dans les filières salées (*Viandes, Poissons, Oeufs* et *Céréales*), alors qu'il est quasi nul dans les boissons.
* **Impact produit :** Notre algorithme de substitution devra comparer les produits **uniquement au sein de leur propre rayon**.

---

## Les produits ultra-transformés contiennent 5x plus de sucres

![w:720](slides_figures/04_sucres_nova.png)

* **Signal de transformation :** Les aliments ultra-transformés (**NOVA 4**) affichent une médiane de <span class="accent">13,2 g de sucres</span> contre **2,8 g** pour les produits peu transformés (NOVA 1-2).
* **Decision modèle :** L'indice `nova_group` sera intégré comme indicateur complémentaire dans le moteur de recommandation.

---

## Produits laitiers : le piège du Paradoxe de Simpson

![w:800](slides_figures/05_paradoxe_laitiers.png)

* **Une tendance trompeuse au niveau global :** Dans les produits laitiers, la corrélation sucre/score s'inverse (`-0,27`) car les **fromages** ont un score dégradé (<span class="accent">médiane 14</span>) sans contenir de sucre.
* **Décision produit :** La substitution doit descendre au niveau du **sous-rayon** (ex. comparer un yaourt avec un yaourt, jamais avec un fromage).

---

## Qualité des données : forte disparité selon les enseignes

![w:820](slides_figures/06_completude_marques.png)

* **Fiabilité hétérogène :** **Nestlé, Casino et Leader Price** dépassent <span class="accent">92 %</span> de fiches complètes sur les 7 nutriments clés.
* **Vigilance sur les grands volumes :** **Carrefour (57 %)** et **Auchan (52 %)** concentrent de nombreuses fiches incomplètes : un filtrage strict s'impose.

---

## Plus de 4 100 anomalies nutritionnelles détectées et filtrées

![w:620](slides_figures/07_controle_atwater.png)

* **Garantir la fiabilité de NutriScope :** Notre pipeline de nettoyage écarte automatiquement les erreurs de saisie avant toute recommandation :
  1. **Contrôle Atwater :** Exclusion des **4 119 fiches** avec un écart énergétique `> 150 kcal`.
  2. **Seuils de sel par rayon :** Plafonnement à `2 g/100 g` pour les boissons et `15 g/100 g` pour les viandes/poissons.
  3. **Suppression des doublons :** Élimination de `sodium_100g` (corrélé à `0,999` avec `salt_100g`).
