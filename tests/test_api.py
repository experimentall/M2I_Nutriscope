import pandas as pd
import pytest
from src.api.core.dependencies import get_df, get_outils, get_assistant
from fastapi.testclient import TestClient
from src.api.main import create_app


@pytest.fixture
def client():
    app = create_app()
    # Utiliser TestClient sans entrer dans le lifespan évite de charger le Parquet/ChromaDB
    # pour les tests unitaires rapides comme /auth/login ou /health.
    return TestClient(app)


@pytest.fixture
def mock_df():
    return pd.DataFrame([
        {
            "code": "3017620422003",
            "nom": "Pâte à tartiner noisettes",
            "marque": "Nutella",
            "rayon": "Pâtes à tartiner",
            "nutriscore": "E",
            "bio": False,
            "incomplet": False,
            "kcal": 539.0,
            "lipides": 30.9,
            "satures": 10.6,
            "sucres": 56.3,
            "sel": 0.107,
            "fibres": 0.0,
            "proteines": 6.3,
        },
        {
            "code": "9999999999991",
            "nom": "Purée de noisettes 100%",
            "marque": "Jean Hervé",
            "rayon": "Pâtes à tartiner",
            "nutriscore": "A",
            "bio": True,
            "incomplet": False,
            "kcal": 635.0,
            "lipides": 55.0,
            "satures": 4.5,
            "sucres": 4.0,
            "sel": 0.01,
            "fibres": 8.0,
            "proteines": 15.0,
        },
        {
            "code": "1001049672",
            "nom": "CARROT CAKE",
            "marque": "Dr. Oetker",
            "rayon": "Snacks sucrés",
            "nutriscore": None,
            "bio": False,
            "incomplet": True,
            "kcal": 365.0,
            "lipides": 20.0,
            "satures": 6.6,
            "sucres": 25.0,
            "sel": 0.65,
            "fibres": None,
            "proteines": 5.4,
        },
    ])


@pytest.fixture
def client_produits(client, mock_df):
    """Surcharge get_df/get_outils et authentifie automatiquement le client."""
    class FauxOutilSubstituts:
        name = "suggest_substitutes"

        def invoke(self, args: dict):
            code = args.get("code")
            if code != "3017620422003":
                return {"statut": "introuvable", "alternatives_saines": []}
            return {
                "statut": "ok",
                "code_initial": code,
                "alternatives_saines": [
                    {
                        "code": "9999999999991",
                        "nom": "Purée de noisettes 100%",
                        "marque": "Jean Hervé",
                        "rayon": "Pâtes à tartiner",
                        "nutriscore": "A",
                        "bio": True,
                        "incomplet": False,
                        "valeurs_100g": {},
                    }
                ],
            }

    class FauxOutils:
        df = mock_df

        def obtenir_outils(self):
            return [FauxOutilSubstituts()]

    client.app.dependency_overrides[get_df] = lambda: mock_df
    client.app.dependency_overrides[get_outils] = lambda: FauxOutils()

    login_resp = client.post("/api/v1/auth/login", data={"username": "admin", "password": "secret"})
    token = login_resp.json()["access_token"]
    client.headers.update({"Authorization": f"Bearer {token}"})

    yield client

    client.headers.pop("Authorization", None)
    client.app.dependency_overrides.clear()


@pytest.fixture
def client_assistant(client):
    """Surcharge get_assistant avec un mock rapide et authentifie le client."""
    class FauxAssistant:
        def demander(self, question: str) -> dict:
            return {
                "modele": "qwen3:8b",
                "latence_s": 0.12,
                "tokens_entree": 150,
                "tokens_sortie": 45,
                "appels_outils": [],
                "reponse": f"Réponse simulée pour : {question}",
            }

    client.app.dependency_overrides[get_assistant] = lambda: FauxAssistant()

    login_resp = client.post("/api/v1/auth/login", data={"username": "admin", "password": "secret"})
    token = login_resp.json()["access_token"]
    client.headers.update({"Authorization": f"Bearer {token}"})

    yield client

    client.headers.pop("Authorization", None)
    client.app.dependency_overrides.clear()


# --- Tests Auth ---

def test_login_returns_a_token(client):
    response = client.post("/api/v1/auth/login", data={"username": "admin", "password": "secret"})
    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer" and body["access_token"].count(".") == 2


def test_wrong_password_returns_401(client):
    response = client.post("/api/v1/auth/login", data={"username": "admin", "password": "wrong"})
    assert response.status_code == 401
    assert response.json()["detail"] == "Identifiants invalides"


# --- Tests Produits ---

def test_get_produit_sans_token_returns_401(client):
    response = client.get("/api/v1/produits/3017620422003")
    assert response.status_code == 401


def test_get_produit_valide(client_produits):
    response = client_produits.get("/api/v1/produits/3017620422003")
    assert response.status_code == 200
    body = response.json()
    assert body["code"] == "3017620422003"
    assert body["nom"] == "Pâte à tartiner noisettes"


def test_get_produit_introuvable_returns_404(client_produits):
    response = client_produits.get("/api/v1/produits/0000000000000")
    assert response.status_code == 404


def test_get_produit_code_invalide_returns_422(client_produits):
    response = client_produits.get("/api/v1/produits/abc12345")
    assert response.status_code == 422


def test_get_produit_score(client_produits):
    response = client_produits.get("/api/v1/produits/3017620422003/score")
    assert response.status_code == 200
    body = response.json()
    assert body["code"] == "3017620422003"
    assert body["nutriscore"] == "E"


def test_get_produit_substituts(client_produits):
    response = client_produits.get("/api/v1/produits/3017620422003/substituts")
    assert response.status_code == 200
    body = response.json()
    assert isinstance(body, list)
    assert len(body) == 1
    assert body[0]["code"] == "9999999999991"


def test_get_produit_sans_nutriscore(client_produits):
    response = client_produits.get("/api/v1/produits/1001049672/score")
    assert response.status_code == 200
    body = response.json()
    assert body["code"] == "1001049672"
    assert body["nutriscore"] is None


# --- Tests Assistant ---

def test_post_assistant_sans_token_returns_401(client):
    response = client.post("/api/v1/assistant", json={"question": "Quel est le Nutri-Score du Nutella ?"})
    assert response.status_code == 401


def test_post_assistant_valide(client_assistant):
    response = client_assistant.post(
        "/api/v1/assistant",
        json={"question": "Donne-moi le Nutri-Score de 34315743"},
    )
    assert response.status_code == 200
    body = response.json()
    assert "reponse" in body
    assert "34315743" in str(body["reponse"])


def test_post_assistant_question_vide_returns_422(client_assistant):
    response = client_assistant.post("/api/v1/assistant", json={"question": ""})
    assert response.status_code == 422


def test_post_assistant_erreur_llm_returns_503(client_assistant):
    class AssistantEnPanne:
        def demander(self, question: str):
            raise ConnectionError("Ollama ne répond pas")

    client_assistant.app.dependency_overrides[get_assistant] = lambda: AssistantEnPanne()

    response = client_assistant.post("/api/v1/assistant", json={"question": "Test panne LLM"})
    assert response.status_code == 503
