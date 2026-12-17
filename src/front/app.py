import extra_streamlit_components as stx
import streamlit as st
from api_client import login, logout, sync_session_from_cookies
from ui_components import (
    NUTRISCORE_FAVICON,
    NUTRISCORE_SIDEBAR_LOGO,
    NUTRISCORE_SIDEBAR_LOGO_DARK,
    afficher_logo_nutriscore,
)

if "theme_mode" not in st.session_state:
    st.session_state["theme_mode"] = "light"

st._config.set_option("theme.base", st.session_state["theme_mode"])

st.set_page_config(
    page_title="NutriScope",
    page_icon=NUTRISCORE_FAVICON,
    layout="centered",
    initial_sidebar_state="auto",
)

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
            submitted = st.form_submit_button(
                "Se connecter", type="primary", width="stretch"
            )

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
    est_sombre = st.session_state["theme_mode"] == "dark"
    logo_sidebar = (
        NUTRISCORE_SIDEBAR_LOGO_DARK if est_sombre else NUTRISCORE_SIDEBAR_LOGO
    )
    st.logo(logo_sidebar, size="large")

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
        st.Page("views/home.py", title="Accueil", icon=":material/home:", default=True),
        st.Page(
            "views/fiche_produit.py",
            title="Consulter une Fiche Produit",
            icon=":material/barcode_scanner:",
        ),
        st.Page(
            "views/nutriscore.py",
            title="Voir le Nutri-Score",
            icon=":material/verified:",
        ),
        st.Page(
            "views/substituts.py",
            title="Trouver des alternatives",
            icon=":material/swap_horiz:",
        ),
        st.Page(
            "views/scanner.py",
            title="Scanner une étiquette",
            icon=":material/image_search:",
        ),
        st.Page(
            "views/assistant.py",
            title="Discuter avec l'Assistant",
            icon=":material/smart_toy:",
        ),
    ]

    pg = st.navigation(pages)

    # Lien discret avec picto dans la sidebar
    est_sombre = st.session_state["theme_mode"] == "dark"
    label_theme = "Mode clair" if est_sombre else "Mode sombre"
    icone_theme = ":material/light_mode:" if est_sombre else ":material/dark_mode:"

    if st.sidebar.button(
        label_theme,
        icon=icone_theme,
        key="btn_theme_sidebar",
        type="tertiary",
        width="stretch",
    ):
        st.session_state["theme_mode"] = "light" if est_sombre else "dark"
        st._config.set_option("theme.base", st.session_state["theme_mode"])
        st.rerun()

    username_affiche = st.session_state.get("username", "")
    st.sidebar.markdown(
        f"""
        <div style="background-color: rgba(33, 195, 84, 0.16); color: var(--text-color); border: 1px solid rgba(33, 195, 84, 0.45);
                    padding: 10px 12px; border-radius: 8px; display: flex; align-items: center; justify-content: center;
                    gap: 8px; margin-bottom: 12px; font-size: 15px;">
            <svg xmlns="http://w3.org" width="18" height="18" viewBox="0 0 24 24" fill="none"
                 stroke="#16a34a" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                <circle cx="12" cy="8" r="4"/><path d="M20 21a8 8 0 0 0-16 0"/>
            </svg>
            <span>Connecté : <strong>{username_affiche}</strong></span>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if st.sidebar.button(
        "Se déconnecter", icon=":material/logout:", key="btn_logout", width="stretch"
    ):
        logout(cookie_manager)
        st.rerun()

    pg.run()

    # Pied de page global (compatible mode clair et mode sombre via variables Streamlit)
    st.divider()
    st.markdown(
        """
        <div style="text-align: center; color: var(--text-color); opacity: 0.78; font-size: 0.85rem; line-height: 1.6; padding-bottom: 1rem;">
            <div>
                Données produits :
                <a href="https://openfoodfacts.org" target="_blank" style="color: var(--primary-color); text-decoration: none;">
                    <strong>Open Food Facts</strong>
                </a>
                (licence <a href="https://opendatacommons.org" target="_blank" style="color: var(--primary-color); text-decoration: none;">ODbL</a>)
            </div>
            <div>
                Méthodologie :
                <a href="https://santepubliquefrance.fr" target="_blank" style="color: var(--primary-color); text-decoration: none;">
                    Nutri-Score (Santé publique France)
                </a>
            </div>
            <div>
                Repères nutritionnels :
                <a href="https://mangerbouger.fr" target="_blank" style="color: var(--primary-color); text-decoration: none;">
                    PNNS (Manger Bouger)
                </a>
                — Licence Ouverte Etalab 2.0
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
