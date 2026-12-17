import streamlit as st
from api_client import check_auth, get_produit
from ui_components import (
    afficher_fiche_detaillee,
    afficher_titre_fiche_produit,
)

check_auth()

afficher_titre_fiche_produit(variante="etiquette_nutri")

with st.form("form_produit"):
    code = st.text_input(
        "Code-barres du produit (EAN)",
        placeholder="Ex. : 2000000151282 (8 à 13 chiffres)",
        help="Le code-barres se trouve sous les barres verticales de l'emballage.",
    )
    _, col_btn = st.columns([3, 1])
    with col_btn:
        submitted = st.form_submit_button("Rechercher", type="primary", width="stretch")

if submitted:
    if not code.strip():
        st.warning("Veuillez saisir un code-barres.")
    else:
        with st.spinner("Recherche du produit..."):
            data, error = get_produit(code.strip())

        if error:
            st.error(error)
        elif data:
            afficher_fiche_detaillee(data)
else:
    st.caption(
        "Saisissez un code-barres ci-dessus ou copiez un exemple depuis la page d'Accueil pour afficher la fiche."
    )
