import streamlit as st
from api_client import check_auth
from ui_components import afficher_logo_nutriscore

# Vérification de l'authentification
check_auth()

# En-tête de bienvenue
afficher_logo_nutriscore(compact=True)

username = st.session_state.get("username", "Utilisateur")
st.title(f"Bienvenue sur NutriScope, {username}")
st.markdown(
    "Explorez la qualité nutritionnelle des produits alimentaires du catalogue **Open Food Facts**, "
    "trouvez leur **Nutri-Score**, comparez des alternatives plus saines et posez vos questions à notre assistant."
)

st.divider()
st.subheader("Accès rapide aux outils")

# Une boîte par ligne, dans l'ordre exact de la sidebar
outils = [
    {
        "titre": ":material/barcode_scanner: Fiche Produit",
        "description": "Consultez la composition complète et les valeurs nutritionnelles d'un produit via son code-barres.",
        "page": "views/fiche_produit.py",
        "label": "Consulter une Fiche Produit",
    },
    {
        "titre": ":material/verified: Nutri-Score",
        "description": "Simulez ou vérifiez le calcul officiel du Nutri-Score (points négatifs, positifs et note finale).",
        "page": "views/nutriscore.py",
        "label": "Voir le Nutri-Score",
    },
    {
        "titre": ":material/swap_horiz: Alternatives",
        "description": "Découvrez des substituts plus sains et mieux notés dans le même rayon alimentaire.",
        "page": "views/substituts.py",
        "label": "Trouver des alternatives",
    },
    {
        "titre": ":material/image_search: Scanner",
        "description": "Importez la photo d'une étiquette nutritionnelle pour en extraire automatiquement les données.",
        "page": "views/scanner.py",
        "label": "Scanner une étiquette",
    },
    {
        "titre": ":material/smart_toy: Assistant",
        "description": "Posez vos questions nutritionnelles et obtenez des réponses sourcées sur les repères officiels (PNNS).",
        "page": "views/assistant.py",
        "label": "Discuter avec l'Assistant",
    },
]

for outil in outils:
    with st.container(border=True):
        st.markdown(f"#### {outil['titre']}")
        st.write(outil["description"])
        st.page_link(
            outil["page"], label=outil["label"], icon=":material/arrow_forward:"
        )

st.divider()

st.subheader("NutriScope en chiffres")
m1, m2, m3 = st.columns(3, border=True)
m1.metric(
    label="Produits analysés",
    value="~300 000",
    delta="Base complète Open Food Facts",
    delta_color="off",
)
m2.metric(
    label="100 % fiable et officiel",
    value="3 guides",
    delta="Programme National Nutrition Santé (PNNS)",
    delta_color="off",
)
m3.metric(
    label="Outils intelligents",
    value="5 modules",
    delta="Fiche, Score, Alternatives, Scan & IA",
    delta_color="off",
)

st.markdown("#### Exemples de codes-barres prêts à tester")
st.caption(
    "Copiez un code-barres ci-dessous pour le tester dans **Fiche Produit**, **Nutri-Score** ou **Alternatives** :"
)

# Exemples de produits issus de votre catalogue (codes présents dans vos tests)
exemples = [
    {"produit": "CABILLAUD HUILE D'OLIVE & BASILIC", "code": "12298587"},
    {"produit": "SPAGHETTI DES ANDES QUINOA AMARANTE", "code": "1134866"},
    {"produit": "CROQUANT AUX AMANDES (Bio)", "code": "1234567891019"},
]

cols_ex = st.columns(len(exemples))
for col, ex in zip(cols_ex, exemples):
    with col, st.container(border=True):
        st.markdown(f"**{ex['produit']}**")
        st.code(ex["code"], language=None)
