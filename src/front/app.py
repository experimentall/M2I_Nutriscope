import streamlit as st
import extra_streamlit_components as stx
from api_client import login, logout, sync_session_from_cookies
from ui_components import NUTRISCORE_FAVICON, NUTRISCORE_SIDEBAR_LOGO, afficher_logo_nutriscore

st.set_page_config(page_title="NutriScope", page_icon=NUTRISCORE_FAVICON, layout="centered", initial_sidebar_state="auto")

cookie_manager = stx.CookieManager(key="nutriscore_cookies")
# Rend l'instance unique accessible en cas de déconnexion automatique (erreur 401)
st.session_state["_cookie_manager"] = cookie_manager

# Restaure la session depuis les cookies
sync_session_from_cookies()

if not st.session_state.get("access_token"):
    # Masque complètement la sidebar et son bouton d'ouverture tant que l'utilisateur n'est pas connecté
    st.markdown(
        """
        <style>
            [data-testid="stSidebar"] {display: none;}
            [data-testid="collapsedControl"] {display: none;}
        </style>
        """,
        unsafe_allow_html=True,
    )
    afficher_logo_nutriscore(compact=False)
    st.subheader("Connexion")

    # Affiche l'alerte de session expirée si l'utilisateur vient d'être redirigé après un 401
    if "auth_error" in st.session_state:
        st.warning(st.session_state.pop("auth_error"))
    else:
        st.info("Veuillez vous connecter pour accéder aux outils NutriScope.")  

    with st.form("login_form"):
        username = st.text_input("Nom d'utilisateur", placeholder="")
        password = st.text_input("Mot de passe", type="password")
        _, col_btn, _ = st.columns([1, 1, 1])
        with col_btn:
            submitted = st.form_submit_button("Se connecter", type="primary", width="stretch")

        if submitted:
            if not username or not password:
                st.error("Tous les champs sont obligatoires.")
            else:
                with st.spinner("Connexion en cours..."):
                    success, message = login(username, password, cookie_manager)
                if success:
                    st.rerun()
                else:
                    st.error(message)

# Si l'utilisateur EST connecté -> menu de navigation
else:
    st.logo(NUTRISCORE_SIDEBAR_LOGO, size="large")
    st.markdown(
            """
            <style>
                [data-testid="stSidebarHeader"] {
                    height: auto !important;
                    padding-top: 16px !important;
                    padding-bottom: 8px !important;
                    justify-content: center !important;
                }
                [data-testid="stSidebarHeader"] img {
                    height: 85px !important;
                    width: auto !important;
                    max-width: 100% !important;
                }
            </style>
            """,
            unsafe_allow_html=True,
        )

    pages = [
        st.Page("views/fiche_produit.py", title="Fiche Produit", icon=":material/barcode_scanner:"),
        st.Page("views/nutriscore.py", title="Nutri-Score", icon=":material/verified:"),
        st.Page("views/substituts.py", title="Alternatives", icon=":material/swap_horiz:"),
        st.Page("views/scanner.py", title="Scanner", icon=":material/image_search:"),
        st.Page("views/assistant.py", title="Assistant", icon=":material/smart_toy:"),
    ]

    pg = st.navigation(pages)
    
    username_affiche = st.session_state.get("username", "")
    st.sidebar.markdown(
        f"""
        <div style="background-color: rgba(33, 195, 84, 0.12); color: #15803d; padding: 10px 12px; 
                    border-radius: 8px; text-align: center; margin-bottom: 12px; font-size: 15px;">
            Connecté : <strong>{username_affiche}</strong>
        </div>
        """,
        unsafe_allow_html=True,
    )

    _, col_btn, _ = st.sidebar.columns([1, 2, 1])
    with col_btn:
        if st.button("Se déconnecter"):
            logout(cookie_manager)
            st.rerun()

    pg.run()