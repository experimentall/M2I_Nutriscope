import streamlit as st
from api_client import check_auth, get_score
from ui_components import afficher_badge_nutriscore, afficher_titre_nutriscore

check_auth()

afficher_titre_nutriscore(variante="jauge_score")

with st.form("form_score"):
    code = st.text_input(
        "Code-barres du produit (EAN)",
        placeholder="Ex. : 2000000151282 (8 à 13 chiffres)",
        help="Le code-barres se trouve sous les barres verticales de l'emballage.",
    )
    _, col_btn = st.columns([3, 1])
    with col_btn:
        submitted = st.form_submit_button(
            "Voir le score", type="primary", width="stretch"
        )

if submitted:
    if not code.strip():
        st.warning("Veuillez saisir un code-barres.")
    else:
        with st.spinner("Récupération du Nutri-Score..."):
            data, error = get_score(code.strip())

        if error:
            st.error(error)
        elif data:
            st.subheader(data.get("nom", "Nom inconnu"))
            afficher_badge_nutriscore(data.get("nutriscore"))

            with st.container(border=True):
                st.markdown(f"**Code-barres :** `{data.get('code')}`")

                st.markdown(f"**Rayon :** {data.get('rayon', 'Non renseigné')}")
                st.markdown(f"**Marque :** {data.get('marque') or 'Non renseignée'}")

                est_bio = "Oui 🌱" if data.get("bio") else "Non"
                st.markdown(f"**Bio :** {est_bio}")
else:
    st.caption(
        "Saisissez un code-barres ci-dessus ou copiez un exemple depuis la page d'Accueil pour afficher la fiche."
    )
