import datetime
import os
import time

import requests
import streamlit as st
from dotenv import load_dotenv

load_dotenv()

BASE_URL = os.getenv("API_BASE_URL", "http://127.0.0.1:8000")
TIMEOUT = int(os.getenv("API_TIMEOUT", "60"))
TIMEOUT_SCAN = int(os.getenv("API_TIMEOUT_SCAN", "120"))


def sync_session_from_cookies():
    # Ignore la restauration par cookie si l'utilisateur vient de cliquer sur déconnexion
    if st.session_state.get("just_logged_out"):
        return
    if "access_token" not in st.session_state:
        token = st.context.cookies.get("nutriscore_token")
        username = st.context.cookies.get("nutriscore_user")
        if token:
            st.session_state["access_token"] = token
            st.session_state["username"] = username or "Utilisateur"


def get_headers() -> dict:
    """Retourne les en-têtes HTTP avec le token JWT s'il existe."""
    token = st.session_state.get("access_token")
    if token:
        return {"Authorization": f"Bearer {token}"}
    return {}


def check_auth():
    """Vérifie si l'utilisateur est connecté. Bloque la page sinon."""
    sync_session_from_cookies()
    if "access_token" not in st.session_state or not st.session_state["access_token"]:
        st.warning("Vous devez être connecté pour accéder à cette page.")
        st.page_link("app.py", label="Aller à la page de connexion")
        st.stop()


def login(username: str, password: str, cookie_manager) -> tuple[bool, str]:
    """Authentifie l'utilisateur via OAuth2 form-data."""
    url = f"{BASE_URL}/api/v1/auth/login"
    payload = {"username": username, "password": password}
    try:
        response = requests.post(url, data=payload, timeout=30)
        if response.status_code == 200:
            data = response.json()
            token = data["access_token"]

            # Sauvegarde en session
            st.session_state["access_token"] = token
            st.session_state["username"] = username
            # Nettoyage du flag de déconnexion
            st.session_state.pop("just_logged_out", None)

            # Sauvegarde dans un cookie navigateur (valable 24h)
            expires = datetime.datetime.now() + datetime.timedelta(days=1)
            cookie_manager.set(
                "nutriscore_token", token, expires_at=expires, key="set_token"
            )
            cookie_manager.set(
                "nutriscore_user", username, expires_at=expires, key="set_user"
            )

            # Laisse 0.5s au composant frontend pour enregistrer les cookies avant le st.rerun()
            time.sleep(0.5)

            return True, "Connexion réussie !"
        elif response.status_code == 401:
            return False, "Identifiants invalides."
        elif response.status_code == 422:
            return False, "Veuillez remplir le nom d'utilisateur et le mot de passe."
        return False, f"Erreur inattendue ({response.status_code})."
    except requests.exceptions.ConnectionError:
        return False, f"Impossible de joindre le serveur API ({BASE_URL})."


def logout(cookie_manager=None):
    """Supprime le token de la session ET des cookies."""
    st.session_state.pop("access_token", None)
    st.session_state.pop("username", None)
    # Active le drapeau 'just_logged_out' et écrase le cookie avec une date expirée en plus du delete()
    st.session_state["just_logged_out"] = True

    cm = cookie_manager or st.session_state.get("_cookie_manager")
    if cm is not None:
        try:
            cm.delete("nutriscore_token", key="del_token")
        except KeyError:
            pass
        try:
            cm.delete("nutriscore_user", key="del_user")
        except KeyError:
            pass
        time.sleep(0.3)


def handle_api_response(response: requests.Response):
    """Gère les codes de retour communs des routes protégées."""
    if response.status_code == 200:
        return response.json(), None
    elif response.status_code == 401:
        logout()
        st.session_state["auth_error"] = (
            "Votre session a expiré. Veuillez vous reconnecter."
        )
        st.rerun()
    elif response.status_code == 404:
        detail = response.json().get("detail", "Ressource introuvable.")
        return None, detail
    elif response.status_code == 422:
        detail = response.json().get("detail")
        if isinstance(detail, str):
            return None, detail
        return (
            None,
            "Format invalide (vérifiez que le code-barres ne contient que des chiffres).",
        )
    elif response.status_code == 503:
        detail = response.json().get("detail", "Service temporairement indisponible.")
        return None, detail
    return None, f"Erreur serveur ({response.status_code})."


def get_produit(code: str):
    res = requests.get(
        f"{BASE_URL}/api/v1/produits/{code}", headers=get_headers(), timeout=TIMEOUT
    )
    return handle_api_response(res)


def get_score(code: str):
    res = requests.get(
        f"{BASE_URL}/api/v1/produits/{code}/score",
        headers=get_headers(),
        timeout=TIMEOUT,
    )
    return handle_api_response(res)


def get_substituts(code: str):
    res = requests.get(
        f"{BASE_URL}/api/v1/produits/{code}/substituts",
        headers=get_headers(),
        timeout=TIMEOUT,
    )
    return handle_api_response(res)


def ask_assistant(question: str):
    payload = {"question": question}
    res = requests.post(
        f"{BASE_URL}/api/v1/assistant",
        json=payload,
        headers=get_headers(),
        timeout=TIMEOUT,
    )
    return handle_api_response(res)


def scan_etiquette(uploaded_file):
    files = {"file": (uploaded_file.name, uploaded_file.getvalue(), uploaded_file.type)}
    try:
        res = requests.post(
            f"{BASE_URL}/api/v1/produits/scanner",
            files=files,
            headers=get_headers(),
            timeout=TIMEOUT_SCAN,
        )
        return handle_api_response(res)
    except requests.exceptions.Timeout:
        return None, "Le modèle de vision a mis trop de temps à répondre."
    except requests.exceptions.ConnectionError:
        return None, "Impossible de joindre le serveur API."
