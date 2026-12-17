import streamlit as st
from api_client import ask_assistant, check_auth, scan_etiquette
from ui_components import (
    afficher_badge_nutriscore,
    afficher_fiche_detaillee,
    afficher_prediction_nutriscore,
    afficher_titre_scanner,
    extraire_produits,
    nettoyer_texte_reponse,
)

check_auth()

afficher_titre_scanner()
st.caption(
    "Importez la photo d'un produit, de son code-barres ou de son tableau nutritionnel "
    "pour l'identifier ou estimer son Nutri-Score par IA."
)
st.caption(
    ":material/smart_toy: **Assistant & Prédiction IA** — Recherche dans le catalogue Open Food Facts "
    "ou estime le Nutri-Score à partir des valeurs nutritionnelles lues. "
    "Vérifiez toujours l'étiquette physique du produit."
)

fichier_image = st.file_uploader(
    "Photo du produit, du code-barres ou du tableau nutritionnel",
    type=["jpg", "jpeg", "png", "webp"],
)

if fichier_image is not None:
    col_img, col_info = st.columns([1, 2])
    with col_img:
        st.image(fichier_image, caption="Aperçu de l'image", width="stretch")
    with col_info:
        st.info(
            "Cliquez sur **Analyser l'étiquette** pour identifier le produit dans le catalogue "
            "ou calculer une estimation de son Nutri-Score."
        )

    _, col_btn = st.columns([3, 1])
    with col_btn:
        lancer_scan = st.button("Analyser l'étiquette", type="primary", width="stretch")

    if lancer_scan:
        with st.spinner(
            "Analyse de l'image et extraction des données nutritionnelles..."
        ):
            scan_data, error = scan_etiquette(fichier_image)

        if error:
            st.error(error)
        elif scan_data:
            statut = scan_data.get("statut")
            nom_ou_code = (scan_data.get("identifiant") or "").strip()
            fiche_catalogue = scan_data.get("fiche_catalogue")
            prediction = scan_data.get("prediction_nutriscore")
            nutriments_lus = scan_data.get("nutriments") or {}
            bloc_assistant = None

            # --- CAS 1 : Produit trouvé directement dans le catalogue via code-barres ---
            if fiche_catalogue:
                st.success(
                    f"Produit identifié dans le catalogue (code **{nom_ou_code}**) :"
                )
                afficher_fiche_detaillee(fiche_catalogue)

            # --- CAS 2 : Code-barres inconnu ou Nom détecté -> Appel à /api/v1/assistant ---
            elif nom_ou_code:
                type_id = (
                    "Code-barres" if scan_data.get("est_code_barres") else "Produit"
                )
                st.success(f"{type_id} détecté sur l'image : **{nom_ou_code}**")
                question = f"Donne-moi le Nutri-Score et les valeurs nutritionnelles de '{nom_ou_code}'"

                with st.spinner("Interrogation de l'assistant nutritionnel..."):
                    assist_data, assist_error = ask_assistant(question)

                if assist_error:
                    st.error(assist_error)
                elif assist_data and "reponse" in assist_data:
                    bloc_assistant = assist_data["reponse"]
                    produits = extraire_produits(bloc_assistant)
                    texte_propre = nettoyer_texte_reponse(
                        bloc_assistant.get("reponse", ""), bool(produits)
                    )

                    if texte_propre:
                        st.markdown("### Réponse de l'assistant")
                        st.info(texte_propre)
                    elif not produits:
                        st.warning("Aucune réponse textuelle reçue de l'assistant.")

                    for prod in produits:
                        afficher_fiche_detaillee(prod)

            # --- CAS 3 : Tableau nutritionnel lu -> Prédiction ---
            if prediction:
                st.markdown("### Nutri-Score estimé")
                afficher_badge_nutriscore(prediction.get("nutriscore_predit"))

                if not fiche_catalogue and not nom_ou_code and nutriments_lus:
                    with st.expander(
                        "Valeurs nutritionnelles extraites (pour 100 g)", expanded=True
                    ):
                        libelles = [
                            ("kcal", "Énergie", "kcal"),
                            ("lipides", "Matières grasses (Lipides)", "g"),
                            ("satures", "dont Acides gras saturés", "g"),
                            ("sucres", "Sucres", "g"),
                            ("fibres", "Fibres alimentaires", "g"),
                            ("proteines", "Protéines", "g"),
                            ("sel", "Sel", "g"),
                        ]
                        lignes_tableau = [
                            {
                                "Nutriment": nom_affiche,
                                "Quantité (100 g)": f"{nutriments_lus[cle]} {unite}"
                                if nutriments_lus.get(cle) is not None
                                else "Non renseigné",
                            }
                            for cle, nom_affiche, unite in libelles
                        ]
                        st.dataframe(lignes_tableau, width="stretch", hide_index=True)

            # --- CAS 4 : Rien d'exploitable ---
            if not fiche_catalogue and not nom_ou_code and not prediction:
                st.error(
                    "Aucun code-barres, nom de produit ni tableau nutritionnel lisible sur cette photo. "
                    "Essayez avec une image plus nette, bien éclairée et cadrée face à l'étiquette."
                )

            # Affichage des détails techniques des 2 appels (VLM + Assistant)
            mesures_vlm = scan_data.get("mesures")
            if mesures_vlm or bloc_assistant or prediction:
                with st.expander("Détails techniques"):
                    if mesures_vlm:
                        st.markdown("**1. Extraction Vision (VLM)**")
                        v1, v2, v3 = st.columns(3)
                        v1.metric("Modèle", mesures_vlm.get("modele", "N/A"))
                        v2.metric(
                            "Latence VLM", f"{mesures_vlm.get('latence_s', 0):.2f} s"
                        )
                        v3.metric(
                            "Tokens (In/Out)",
                            f"{mesures_vlm.get('tokens_entree', 0)} / {mesures_vlm.get('tokens_sortie', 0)}",
                        )

                    if bloc_assistant:
                        if mesures_vlm:
                            st.divider()
                        st.markdown("**2. Analyse Nutritionnelle (Assistant LLM)**")
                        a1, a2, a3 = st.columns(3)
                        a1.metric("Modèle", bloc_assistant.get("modele", "N/A"))
                        a2.metric(
                            "Latence LLM", f"{bloc_assistant.get('latence_s', 0):.2f} s"
                        )
                        a3.metric(
                            "Tokens (In/Out)",
                            f"{bloc_assistant.get('tokens_entree', 0)} / {bloc_assistant.get('tokens_sortie', 0)}",
                        )

                    if prediction:
                        if mesures_vlm or bloc_assistant:
                            st.divider()
                        afficher_prediction_nutriscore(prediction)
