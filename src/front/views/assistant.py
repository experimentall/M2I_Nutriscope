import json
import re

import streamlit as st
from api_client import ask_assistant, check_auth
from ui_components import afficher_fiche_detaillee, afficher_titre_assistant

check_auth()

afficher_titre_assistant(variante="robot_nutri")
st.caption(
    "Posez une question sur un produit, comparez deux articles ou demandez des conseils nutritionnels."
)
st.caption(
    ":material/smart_toy: **Assistant IA** — Répond uniquement à partir du catalogue Open Food Facts et des guides officiels (PNNS). "
    "L'IA peut commettre des erreurs : vérifiez toujours l'étiquette physique du produit."
)

# Mapping
NUTRIMENTS_MAP = {
    "énergie": "kcal",
    "energie": "kcal",
    "lipides": "lipides",
    "matières grasses": "lipides",
    "acides gras saturés": "satures",
    "sucres": "sucres",
    "sel": "sel",
    "fibres": "fibres",
    "protéines": "proteines",
    "proteines": "proteines",
}
_NOMS_NUTRIMENTS_REGEX = "|".join(re.escape(k) for k in NUTRIMENTS_MAP)
MOTIF_NUTRIMENT = re.compile(
    rf"^([-•*]\s*)?\*{{0,2}}({_NOMS_NUTRIMENTS_REGEX})\*{{0,2}}\s*:", re.IGNORECASE
)
MOTIF_ENTETE_PRODUIT = re.compile(
    r"^(?:\d+\.\s*)?\*{0,2}(.+?)\*{0,2}\s*\(code-barres\s*:\s*(\d+)\)(.*)$",
    re.IGNORECASE,
)
MOTIF_ALTERNATIVE = re.compile(
    r"^(\d+\.)\s*\*{0,2}(.+?)\*{0,2}\s*\(code-barres\s*:\s*(\d+)\)", re.IGNORECASE
)


# Extraction dédiée aux retours structurés des outils LangChain
def _extraire_depuis_outils(appels_outils: list[dict]) -> list[dict]:
    produits = []
    for appel in appels_outils:
        res = appel.get("resultat")
        if isinstance(res, str):
            try:
                res = json.loads(res)
            except json.JSONDecodeError:
                continue
        if isinstance(res, dict):
            produits.extend(res.get("produits", []))
            produits.extend(res.get("alternatives_saines", []))
            if "code" in res and "nom" in res:
                produits.append(res)
    return [p for p in produits if isinstance(p, dict) and p.get("code")]


# Reconstruit une fiche si le LLM a écrit le produit uniquement dans sa réponse texte
def _extraire_depuis_texte(texte: str) -> list[dict]:
    produits, courant = [], None
    for ligne in map(str.strip, texte.splitlines()):
        if not ligne:
            continue
        if match_h := MOTIF_ENTETE_PRODUIT.match(ligne):
            if courant:
                produits.append(courant)
            nom, code, reste = match_h.groups()
            rayon = re.search(r"Rayon\s*:\s*([^—\n]+)", reste, re.IGNORECASE)
            marque = re.search(r"Marque\s*:\s*([^—\n]+)", reste, re.IGNORECASE)
            score = re.search(r"Nutri-Score\s*:\s*([A-E])", reste, re.IGNORECASE)
            courant = {
                "code": code.strip(),
                "nom": nom.strip(),
                "rayon": rayon.group(1).strip() if rayon else "Non renseigné",
                "marque": marque.group(1).strip() if marque else None,
                "nutriscore": score.group(1).upper() if score else None,
                "incomplet": False,
                "valeurs_100g": {},
            }
            if re.search(r"—\s*Bio\b", reste, re.IGNORECASE):
                courant["bio"] = True
        elif courant and (
            match_n := re.match(
                rf"^([-•*]\s*)?\*{{0,2}}({_NOMS_NUTRIMENTS_REGEX})\*{{0,2}}\s*:\s*([0-9]+[.,]?[0-9]*)",
                ligne,
                re.IGNORECASE,
            )
        ):
            cle = NUTRIMENTS_MAP[match_n.group(2).lower()]
            courant["valeurs_100g"][cle] = float(match_n.group(3).replace(",", "."))
    if courant:
        produits.append(courant)

    return produits


# Orchestre l'extraction et dédoublonne en 4 lignes
def extraire_produits(bloc_reponse: dict) -> list[dict]:
    candidats = _extraire_depuis_outils(bloc_reponse.get("appels_outils", []))
    if not candidats:
        candidats = _extraire_depuis_texte(bloc_reponse.get("reponse", ""))
    uniques = {str(p["code"]): p for p in candidats}
    return list(uniques.values())


# Nettoie le texte redondant tout en gardant les titres d'alternatives et les sources
def nettoyer_texte_reponse(texte: str, a_des_fiches: bool) -> str:
    if not a_des_fiches or not texte:
        return texte

    lignes = []
    for ligne in texte.splitlines():
        s = ligne.strip()
        if not s:
            if lignes and lignes[-1] != "":
                lignes.append("")
        elif match_alt := MOTIF_ALTERNATIVE.match(s):
            num, nom, code = match_alt.groups()
            lignes.append(f"**{num} {nom.strip()}** (code-barres : `{code}`)")
        elif not (
            "code-barres" in s.lower() and "nutri-score" in s.lower()
        ) and not MOTIF_NUTRIMENT.match(s):
            lignes.append(ligne)

    return "\n".join(lignes).strip()


# --- Interface utilisateur ---
with st.form("form_assistant"):
    question = st.text_area(
        "Votre question",
        placeholder="Ex. : Donne moi le Nutri-Score et les valeurs nutritionnelles de 2000000151282 et explique ce qui pèse sur son score",
        max_chars=1000,
        height=100,
    )
    _, col_btn = st.columns([3, 1])
    with col_btn:
        submitted = st.form_submit_button(
            "Envoyer à l'assistant", type="primary", width="stretch"
        )

if submitted:
    if len(question.strip()) < 2:
        st.warning("Votre question doit contenir au moins 2 caractères.")
    else:
        with st.spinner(
            "L'assistant analyse votre demande (cela peut prendre quelques secondes)..."
        ):
            data, error = ask_assistant(question.strip())

        if error:
            st.error(error)
        elif data and "reponse" in data:
            bloc = data["reponse"]
            produits = extraire_produits(bloc)
            texte_propre = nettoyer_texte_reponse(
                bloc.get("reponse", ""), bool(produits)
            )

            if texte_propre:
                st.markdown("### Réponse de l'assistant")
                st.info(texte_propre)
            elif not produits:
                st.warning("Aucune réponse textuelle reçue.")

            for prod in produits:
                afficher_fiche_detaillee(prod)

            with st.expander("Détails techniques"):
                col1, col2, col3 = st.columns(3)
                col1.metric("Modèle", bloc.get("modele", "N/A"))
                col2.metric("Latence", f"{bloc.get('latence_s', 0):.2f} s")
                col3.metric(
                    "Tokens (In/Out)",
                    f"{bloc.get('tokens_entree', 0)} / {bloc.get('tokens_sortie', 0)}",
                )

                # st.divider()
                # st.markdown("**Réponse brute de l'assistant :**")
                # st.markdown(bloc.get("reponse", "Aucune réponse textuelle reçue."))
