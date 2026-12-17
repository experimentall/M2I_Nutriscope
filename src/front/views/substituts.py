import streamlit as st
from api_client import check_auth, get_substituts
from ui_components import afficher_fiche_detaillee, afficher_titre_substituts

check_auth()

afficher_titre_substituts(variante="fleches_saines")


def badge_rang_svg(rang: int) -> str:
    couleurs_rang = {
        1: "#038141",
        2: "#85BB2F",
        3: "#FECB02",
    }
    couleur = couleurs_rang.get(rang, "#038141")
    couleur_texte = "#1E293B" if rang == 3 else "white"
    return f"""
    <svg width="32" height="32" viewBox="0 0 36 36" fill="none" xmlns="http://w3.org" style="flex-shrink: 0;">
        <circle cx="18" cy="18" r="16" fill="{couleur}" stroke="#1E293B" stroke-width="2.5"/>
        <text x="18" y="23.5" text-anchor="middle" fill="{couleur_texte}" font-family="Arial, sans-serif" font-weight="900" font-size="16">{rang}</text>
    </svg>
    """.strip()


with st.form("form_substituts"):
    code = st.text_input(
        "Code-barres du produit (EAN)",
        placeholder="Ex. : 2000000151282 (8 à 13 chiffres)",
        help="Le code-barres se trouve sous les barres verticales de l'emballage.",
    )
    _, col_btn = st.columns([3, 1])
    with col_btn:
        submitted = st.form_submit_button(
            "Trouver des alternatives", type="primary", width="stretch"
        )

if submitted:
    if not code.strip():
        st.warning("Veuillez saisir un code-barres.")
    else:
        with st.spinner("Recherche d'alternatives dans le même rayon..."):
            data, error = get_substituts(code.strip())

        if error:
            st.error(error)
        elif data is not None:
            if len(data) == 0:
                st.info("Aucune alternative plus saine trouvée dans ce rayon.")
            else:
                label_alt = (
                    "1 alternative trouvée :"
                    if len(data) == 1
                    else f"{len(data)} alternatives trouvées :"
                )
                st.success(label_alt)

                # Affichage complet de chaque substitut (fiche + badge + valeurs nutritionnelles)
                for index, item in enumerate(data, start=1):
                    nom_produit = item.get("nom", "Nom inconnu")
                    st.markdown(
                        f"""
                        <div style="display: flex; align-items: center; gap: 12px; margin-top: 8px; margin-bottom: -12px;">
                            {badge_rang_svg(index)}
                            <h3 style="margin: 0; padding: 0; font-size: 1.5rem; font-weight: 700;">{nom_produit}</h3>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
                    # On passe item sans "nom" pour éviter le doublon de titre avec st.subheader dans afficher_fiche_detaillee
                    item_sans_titre = {**item, "nom": ""}
                    afficher_fiche_detaillee(item_sans_titre)
                    st.divider()
else:
    st.caption(
        "Saisissez un code-barres ci-dessus ou copiez un exemple depuis la page d'Accueil pour afficher la fiche."
    )
