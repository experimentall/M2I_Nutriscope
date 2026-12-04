# ADR : Choix du framework Frontend (Streamlit)

## Contexte et décision
Pour créer l'interface utilisateur de **NutriScope** (recherche de produits, affichage du Nutri-Score, alternatives plus saines et assistant IA), nous avons choisi d'utiliser **Streamlit**. Comme tout le reste du projet (l'API FastAPI et les outils IA) est déjà codé en Python, ce framework permet de développer tout le front uniquement en Python, sans avoir besoin d'apprendre un nouveau langage ni un framework JavaScript complexe comme React ou Vue.

## Conséquences et limites acceptées
Grâce à Streamlit, nous pouvons mettre en place rapidement une application multipage propre, afficher des tableaux de données et gérer la connexion des utilisateurs de façon simple. En contrepartie, nous acceptons certaines contraintes liées à cet outil, comme le rechargement de la page à chaque clic, une personnalisation visuelle un peu plus limitée et le recours à un composant externe pour garder la session active après un rafraîchissement, ce qui reste largement suffisant pour notre première version.
