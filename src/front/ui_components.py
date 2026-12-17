import json
import re

import streamlit as st
from PIL import Image, ImageDraw, ImageFont


def creer_favicon_nutriscore() -> Image.Image:
    img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    couleurs = ["#038141", "#85BB2F", "#FECB02", "#EE8100", "#E63E11"]
    largeur = 10
    espace = 2
    for i, couleur in enumerate(couleurs):
        x0 = 3 + i * (largeur + espace)
        draw.rounded_rectangle([x0, 10, x0 + largeur, 54], radius=3, fill=couleur)
    return img


NUTRISCORE_FAVICON = creer_favicon_nutriscore()

COULEURS_NUTRISCORE = {
    "A": ("#038141", "Excellente qualité nutritionnelle"),
    "B": ("#85BB2F", "Bonne qualité nutritionnelle"),
    "C": ("#FECB02", "Qualité nutritionnelle moyenne"),
    "D": ("#EE8100", "Qualité nutritionnelle médiocre"),
    "E": ("#E63E11", "Qualité nutritionnelle limitée"),
}


def afficher_logo_nutriscore(compact: bool = False):
    """Affiche le logo NutriScope avec les 5 pastilles colorées A B C D E centrées."""
    taille_lettre = "15px" if compact else "22px"
    padding = "4px 9px" if compact else "6px 14px"
    taille_titre = "26px" if compact else "38px"

    pastilles = "".join(
        f'<span style="background-color:{couleur}; color:white; font-size:{taille_lettre}; '
        f'font-weight:900; padding:{padding}; border-radius:8px; display:inline-block;">{lettre}</span>'
        for lettre, (couleur, _) in COULEURS_NUTRISCORE.items()
    )

    st.markdown(
        f"""
        <div style="display: flex; flex-direction: column; align-items: center; text-align: center; width: 100%; margin-bottom: 12px;">
            <div style="display: flex; justify-content: center; gap: 6px; margin-bottom: 8px;">
                {pastilles}
            </div>
            <div style="font-size: {taille_titre}; font-weight: 900; letter-spacing: -0.5px; color: inherit; width: 100%; text-align: center;">
                NutriScope
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def creer_banniere_logo_sidebar(dark_mode: bool = False) -> Image.Image:
    largeur_img, hauteur_img = 420, 120
    img = Image.new("RGBA", (largeur_img, hauteur_img), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    grades = [
        ("A", "#038141"),
        ("B", "#85BB2F"),
        ("C", "#FECB02"),
        ("D", "#EE8100"),
        ("E", "#E63E11"),
    ]

    # Dessin des 5 pastilles centrées en haut
    w_box, h_box, gap = 46, 42, 8
    total_w = len(grades) * w_box + (len(grades) - 1) * gap
    start_x = (largeur_img - total_w) // 2

    try:
        font_badge = ImageFont.truetype("arialbd.ttf", 26)
        font_titre = ImageFont.truetype("arialbd.ttf", 40)
    except OSError:
        font_badge = ImageFont.load_default()
        font_titre = ImageFont.load_default()

    for i, (lettre, couleur) in enumerate(grades):
        x0 = start_x + i * (w_box + gap)
        draw.rounded_rectangle([x0, 8, x0 + w_box, 8 + h_box], radius=10, fill=couleur)
        bbox = draw.textbbox((0, 0), lettre, font=font_badge)
        tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
        draw.text(
            (x0 + (w_box - tw) // 2, 8 + (h_box - th) // 2 - 2),
            lettre,
            fill="white",
            font=font_badge,
        )

    # Dessin du nom "NutriScope" adapté au thème (clair ou sombre)
    titre = "NutriScope"
    couleur_titre = "#F8FAFC" if dark_mode else "#1E293B"
    bbox_t = draw.textbbox((0, 0), titre, font=font_titre)
    tw_t = bbox_t[2] - bbox_t[0]
    draw.text(
        ((largeur_img - tw_t) // 2, 62), titre, fill=couleur_titre, font=font_titre
    )

    return img


NUTRISCORE_SIDEBAR_LOGO = creer_banniere_logo_sidebar(dark_mode=False)
NUTRISCORE_SIDEBAR_LOGO_DARK = creer_banniere_logo_sidebar(dark_mode=True)


def afficher_badge_nutriscore(nutriscore: str | None):
    """Affiche le grand bandeau visuel Nutri-Score (A à E) avec mise en avant de la note."""
    if not nutriscore or nutriscore.upper() not in COULEURS_NUTRISCORE:
        st.markdown(
            """
            <div style="background-color: #f0f2f6; border-radius: 12px; padding: 20px; text-align: center; margin: 15px 0;">
                <span style="font-size: 28px; font-weight: bold; color: #555;">Nutri-Score : Non renseigné</span>
            </div>
            """,
            unsafe_allow_html=True,
        )
        return

    lettre_active = nutriscore.upper()
    couleur_active, description = COULEURS_NUTRISCORE[lettre_active]

    blocs_html = ""
    for lettre, (hex_color, _) in COULEURS_NUTRISCORE.items():
        if lettre == lettre_active:
            style = (
                f"background-color: {hex_color}; color: white; font-size: 56px; font-weight: 900; "
                "padding: 12px 28px; border-radius: 16px; border: 4px solid white; "
                "box-shadow: 0 6px 18px rgba(0,0,0,0.25); transform: scale(1.15); z-index: 2;"
            )
        else:
            style = (
                f"background-color: {hex_color}; color: rgba(255,255,255,0.65); font-size: 28px; font-weight: 700; "
                "padding: 10px 18px; border-radius: 10px; opacity: 0.45;"
            )
        blocs_html += f'<div style="{style}">{lettre}</div>'

    st.markdown(
        f"""
        <div style="background-color: #f8f9fa; border: 1px solid #e0e0e0; border-radius: 16px; padding: 24px; text-align: center; margin: 15px 0;">
            <div style="font-size: 14px; text-transform: uppercase; letter-spacing: 1.5px; color: #666; margin-bottom: 12px; font-weight: 700;">
                NUTRI-SCORE
            </div>
            <div style="display: flex; justify-content: center; align-items: center; gap: 10px; margin-bottom: 16px;">
                {blocs_html}
            </div>
            <div style="font-size: 18px; font-weight: 700; color: {couleur_active};">
                {description}
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def badge_score_html(nutriscore: str | None) -> str:
    """Retourne le HTML d'une pastille compacte Nutri-Score (pour les cartes substituts ou fiches)."""
    if not nutriscore or nutriscore.upper() not in COULEURS_NUTRISCORE:
        return '<span style="background-color:#ccc; color:#333; padding:6px 14px; border-radius:8px; font-weight:bold;">N/A</span>'

    lettre = nutriscore.upper()
    bg, _ = COULEURS_NUTRISCORE[lettre]
    return (
        f'<span style="background-color:{bg}; color:white; font-size:22px; font-weight:900; '
        f'padding:6px 16px; border-radius:10px; display:inline-block;">Nutri-Score {lettre}</span>'
    )


LOGOS_FICHE_PRODUIT = {
    # Option 1 : Fiche produit avec code-barres EAN et pastille verte Nutri-Score A
    "fiche_ean": """
    <svg width="42" height="42" viewBox="0 0 48 48" fill="none" xmlns="http://w3.org">
        <rect x="6" y="4" width="32" height="40" rx="6" fill="#F8FAFC" stroke="#1E293B" stroke-width="3"/>
        <rect x="13" y="13" width="3" height="14" rx="1" fill="#1E293B"/>
        <rect x="18" y="13" width="2" height="14" rx="1" fill="#1E293B"/>
        <rect x="22" y="13" width="4" height="14" rx="1" fill="#1E293B"/>
        <rect x="28" y="13" width="2" height="14" rx="1" fill="#1E293B"/>
        <line x1="13" y1="33" x2="25" y2="33" stroke="#64748B" stroke-width="2.5" stroke-linecap="round"/>
        <circle cx="36" cy="36" r="9" fill="#038141" stroke="white" stroke-width="2"/>
        <path d="M32.5 36L35 38.5L39.5 33.5" stroke="white" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>
    </svg>
    """,
    # Option 2 : Loupe d'inspection sur un code-barres
    "loupe_ean": """
    <svg width="42" height="42" viewBox="0 0 48 48" fill="none" xmlns="http://w3.org">
        <circle cx="21" cy="21" r="15" fill="#F0FDF4" stroke="#038141" stroke-width="3.5"/>
        <rect x="14" y="15" width="2.5" height="12" rx="1" fill="#1E293B"/>
        <rect x="18.5" y="15" width="4" height="12" rx="1" fill="#1E293B"/>
        <rect x="24.5" y="15" width="2.5" height="12" rx="1" fill="#1E293B"/>
        <line x1="32" y1="32" x2="42" y2="42" stroke="#1E293B" stroke-width="4" stroke-linecap="round"/>
    </svg>
    """,
    # Option 3 : Étiquette nutritionnelle aux 5 couleurs Nutri-Score
    "etiquette_nutri": """
    <svg width="42" height="42" viewBox="0 0 48 48" fill="none" xmlns="http://w3.org">
        <rect x="8" y="4" width="32" height="40" rx="6" fill="#FFFFFF" stroke="#1E293B" stroke-width="3"/>
        <rect x="13" y="10" width="4" height="8" rx="1.5" fill="#038141"/>
        <rect x="18" y="10" width="4" height="8" rx="1.5" fill="#85BB2F"/>
        <rect x="23" y="10" width="4" height="8" rx="1.5" fill="#FECB02"/>
        <rect x="28" y="10" width="4" height="8" rx="1.5" fill="#EE8100"/>
        <rect x="33" y="10" width="3" height="8" rx="1.5" fill="#E63E11"/>
        <line x1="13" y1="24" x2="35" y2="24" stroke="#1E293B" stroke-width="2.5" stroke-linecap="round"/>
        <line x1="13" y1="30" x2="29" y2="30" stroke="#64748B" stroke-width="2.5" stroke-linecap="round"/>
        <line x1="13" y1="36" x2="33" y2="36" stroke="#64748B" stroke-width="2.5" stroke-linecap="round"/>
    </svg>
    """,
}


def afficher_titre_fiche_produit(variante: str = "fiche_ean"):
    """Affiche l'en-tête de la page Fiche Produit avec un logo SVG dédié."""
    svg = LOGOS_FICHE_PRODUIT.get(variante, LOGOS_FICHE_PRODUIT["fiche_ean"]).strip()
    st.markdown(
        f"""
        <div style="display: flex; align-items: center; gap: 14px; margin-bottom: 18px;">
            <div style="flex-shrink: 0; display: flex; align-items: center;">
                {svg}
            </div>
            <h1 style="margin: 0; padding: 0; font-size: 2.1rem; font-weight: 800; line-height: 1.2;">
                Consulter la fiche d'un produit
            </h1>
        </div>
        """,
        unsafe_allow_html=True,
    )


LOGOS_NUTRISCORE_PAGE = {
    # Option 1 : Jauge de score nutritionnel aux 5 couleurs officielles
    "jauge_score": """
    <svg width="42" height="42" viewBox="0 0 48 48" fill="none" xmlns="http://w3.org">
        <rect x="4" y="6" width="40" height="36" rx="8" fill="#F8FAFC" stroke="#1E293B" stroke-width="3"/>
        <path d="M10 30 A14 14 0 0 1 15 19" stroke="#038141" stroke-width="5" stroke-linecap="round"/>
        <path d="M16 18 A14 14 0 0 1 23 16" stroke="#85BB2F" stroke-width="5" stroke-linecap="round"/>
        <path d="M25 16 A14 14 0 0 1 32 18" stroke="#FECB02" stroke-width="5" stroke-linecap="round"/>
        <path d="M33 19 A14 14 0 0 1 37 25" stroke="#EE8100" stroke-width="5" stroke-linecap="round"/>
        <path d="M37.5 26.5 A14 14 0 0 1 38 30" stroke="#E63E11" stroke-width="5" stroke-linecap="round"/>
        <line x1="24" y1="31" x2="15" y2="21" stroke="#1E293B" stroke-width="3" stroke-linecap="round"/>
        <circle cx="24" cy="31" r="3.5" fill="#1E293B"/>
    </svg>
    """,
    # Option 2 : Étiquette / vignette Nutri-Score avec lettre A mise en valeur
    "etiquette_score": """
    <svg width="42" height="42" viewBox="0 0 48 48" fill="none" xmlns="http://w3.org">
        <rect x="6" y="6" width="36" height="36" rx="8" fill="#FFFFFF" stroke="#1E293B" stroke-width="3"/>
        <rect x="11" y="11" width="14" height="16" rx="4" fill="#038141"/>
        <text x="18" y="23.5" text-anchor="middle" fill="white" font-family="Arial, sans-serif" font-weight="900" font-size="13">A</text>
        <rect x="28" y="13" width="9" height="3" rx="1.5" fill="#85BB2F"/>
        <rect x="28" y="18" width="9" height="3" rx="1.5" fill="#FECB02"/>
        <rect x="28" y="23" width="9" height="3" rx="1.5" fill="#EE8100"/>
        <rect x="11" y="31" width="26" height="5" rx="2.5" fill="#E2E8F0"/>
        <rect x="11" y="31" width="16" height="5" rx="2.5" fill="#038141"/>
    </svg>
    """,
    # Option 3 : Macaron / médaille nutritionnelle avec coche
    "medaille_nutri": """
    <svg width="42" height="42" viewBox="0 0 48 48" fill="none" xmlns="http://w3.org">
        <circle cx="24" cy="21" r="14" fill="#038141" stroke="#1E293B" stroke-width="3"/>
        <path d="M18.5 21L22 24.5L29.5 17" stroke="white" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>
        <path d="M17 33L14 43L24 38.5L34 43L31 33" fill="#85BB2F" stroke="#1E293B" stroke-width="2.5" stroke-linejoin="round"/>
    </svg>
    """,
}


def afficher_titre_nutriscore(variante: str = "jauge_score"):
    """Affiche l'en-tête de la page Nutri-Score avec un logo SVG dédié."""
    svg = LOGOS_NUTRISCORE_PAGE.get(
        variante, LOGOS_NUTRISCORE_PAGE["jauge_score"]
    ).strip()
    st.markdown(
        f"""
        <div style="display: flex; align-items: center; gap: 14px; margin-bottom: 18px;">
            <div style="flex-shrink: 0; display: flex; align-items: center;">
                {svg}
            </div>
            <h1 style="margin: 0; padding: 0; font-size: 2.1rem; font-weight: 800; line-height: 1.2;">
                Consulter le Nutri-Score
            </h1>
        </div>
        """,
        unsafe_allow_html=True,
    )


LOGOS_SUBSTITUTS_PAGE = {
    # Option 1 : Remplacement d'un nutriscore D (orange) vers un nutriscore A (vert)
    "echange_grade": """
    <svg width="42" height="42" viewBox="0 0 48 48" fill="none" xmlns="http://w3.org">
        <rect x="4" y="18" width="16" height="22" rx="4" fill="#EE8100" stroke="#1E293B" stroke-width="2.5"/>
        <text x="12" y="33.5" text-anchor="middle" fill="white" font-family="Arial, sans-serif" font-weight="900" font-size="13">D</text>
        <rect x="28" y="6" width="16" height="22" rx="4" fill="#038141" stroke="#1E293B" stroke-width="2.5"/>
        <text x="36" y="21.5" text-anchor="middle" fill="white" font-family="Arial, sans-serif" font-weight="900" font-size="13">A</text>
        <path d="M12 13 C12 8, 18 7, 23 9" stroke="#038141" stroke-width="2.8" stroke-linecap="round"/>
        <path d="M21 6 L24.5 9.5 L20.5 12" stroke="#038141" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round"/>
        <path d="M36 33 C36 38, 30 39, 25 37" stroke="#EE8100" stroke-width="2.8" stroke-linecap="round"/>
        <path d="M27 40 L23.5 36.5 L27.5 34" stroke="#EE8100" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round"/>
    </svg>
    """,
    # Option 2 : Flèches circulaires d'échange autour d'une feuille verte
    "fleches_saines": """
    <svg width="42" height="42" viewBox="0 0 48 48" fill="none" xmlns="http://w3.org">
        <path d="M10 21 A14 14 0 0 1 35 13" stroke="#038141" stroke-width="3.2" stroke-linecap="round"/>
        <path d="M36 8 L36 14 L30 14" stroke="#038141" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round"/>
        <path d="M38 27 A14 14 0 0 1 13 35" stroke="#85BB2F" stroke-width="3.2" stroke-linecap="round"/>
        <path d="M12 40 L12 34 L18 34" stroke="#85BB2F" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round"/>
        <path d="M24 17 C29 17, 31 21, 31 25 C31 29, 27 31, 23 31 C19 31, 17 28, 17 25 C17 20, 21 17, 24 17 Z" fill="#038141"/>
        <path d="M20 28 L27 21" stroke="white" stroke-width="2.2" stroke-linecap="round"/>
    </svg>
    """,
    # Option 3 : Comparaison de deux produits avec coche verte sur le meilleur choix
    "comparaison_choix": """
    <svg width="42" height="42" viewBox="0 0 48 48" fill="none" xmlns="http://w3.org">
        <rect x="4" y="10" width="17" height="28" rx="4" fill="#F1F5F9" stroke="#64748B" stroke-width="2.5"/>
        <line x1="8" y1="18" x2="17" y2="18" stroke="#94A3B8" stroke-width="2.5" stroke-linecap="round"/>
        <line x1="8" y1="24" x2="15" y2="24" stroke="#94A3B8" stroke-width="2.5" stroke-linecap="round"/>
        <rect x="27" y="10" width="17" height="28" rx="4" fill="#F0FDF4" stroke="#038141" stroke-width="3"/>
        <circle cx="35.5" cy="24" r="5.5" fill="#038141"/>
        <path d="M33 24 L34.8 25.8 L38.2 22.2" stroke="white" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
    </svg>
    """,
}


def afficher_titre_substituts(variante: str = "echange_grade"):
    """Affiche l'en-tête de la page Substituts avec un logo SVG dédié."""
    svg = LOGOS_SUBSTITUTS_PAGE.get(
        variante, LOGOS_SUBSTITUTS_PAGE["echange_grade"]
    ).strip()
    st.markdown(
        f"""
        <div style="display: flex; align-items: center; gap: 14px; margin-bottom: 18px;">
            <div style="flex-shrink: 0; display: flex; align-items: center;">
                {svg}
            </div>
            <h1 style="margin: 0; padding: 0; font-size: 2.1rem; font-weight: 800; line-height: 1.2;">
                Alternatives plus saines
            </h1>
        </div>
        """,
        unsafe_allow_html=True,
    )


LOGOS_ASSISTANT_PAGE = {
    # Option 1 : Petit robot assistant avec antenne verte et barres Nutri-Score
    "robot_nutri": """
    <svg width="42" height="42" viewBox="0 0 48 48" fill="none" xmlns="http://w3.org">
        <line x1="24" y1="5" x2="24" y2="11" stroke="#1E293B" stroke-width="3" stroke-linecap="round"/>
        <circle cx="24" cy="4.5" r="3" fill="#038141"/>
        <rect x="9" y="11" width="30" height="24" rx="7" fill="#F8FAFC" stroke="#1E293B" stroke-width="3"/>
        <circle cx="18" cy="21" r="2.8" fill="#038141"/>
        <circle cx="30" cy="21" r="2.8" fill="#038141"/>
        <rect x="16" y="28" width="16" height="3" rx="1.5" fill="#85BB2F"/>
        <path d="M16 39 H32" stroke="#1E293B" stroke-width="3" stroke-linecap="round"/>
    </svg>
    """,
    # Option 2 : Bulle de discussion IA avec les 5 barres colorées Nutri-Score
    "bulle_ia": """
    <svg width="42" height="42" viewBox="0 0 48 48" fill="none" xmlns="http://w3.org">
        <path d="M8 10 C8 7.8 9.8 6 12 6 H36 C38.2 6 40 7.8 40 10 V28 C40 30.2 38.2 32 36 32 H19 L11 40 V32 H12 C9.8 32 8 30.2 8 28 V10 Z" fill="#F8FAFC" stroke="#1E293B" stroke-width="3" stroke-linejoin="round"/>
        <rect x="14" y="14" width="3.2" height="10" rx="1.5" fill="#038141"/>
        <rect x="18.7" y="14" width="3.2" height="10" rx="1.5" fill="#85BB2F"/>
        <rect x="23.4" y="14" width="3.2" height="10" rx="1.5" fill="#FECB02"/>
        <rect x="28.1" y="14" width="3.2" height="10" rx="1.5" fill="#EE8100"/>
        <rect x="32.8" y="14" width="3.2" height="10" rx="1.5" fill="#E63E11"/>
    </svg>
    """,
    # Option 3 : Étincelle IA entourée des pastilles de couleur
    "etincelle_nutri": """
    <svg width="42" height="42" viewBox="0 0 48 48" fill="none" xmlns="http://w3.org">
        <path d="M22 6 C22 15 15 22 6 22 C15 22 22 29 22 38 C22 29 29 22 38 22 C29 22 22 15 22 6 Z" fill="#038141" stroke="#1E293B" stroke-width="2.5" stroke-linejoin="round"/>
        <circle cx="38" cy="11" r="3.5" fill="#85BB2F"/>
        <circle cx="39" cy="36" r="4" fill="#FECB02"/>
        <circle cx="11" cy="38" r="3" fill="#EE8100"/>
    </svg>
    """,
}


def afficher_titre_assistant(variante: str = "robot_nutri"):
    """Affiche l'en-tête de la page Assistant avec un logo SVG dédié."""
    svg = LOGOS_ASSISTANT_PAGE.get(
        variante, LOGOS_ASSISTANT_PAGE["robot_nutri"]
    ).strip()
    st.markdown(
        f"""
        <div style="display: flex; align-items: center; gap: 14px; margin-bottom: 10px;">
            <div style="flex-shrink: 0; display: flex; align-items: center;">
                {svg}
            </div>
            <h1 style="margin: 0; padding: 0; font-size: 2.1rem; font-weight: 800; line-height: 1.2;">
                Assistant NutriScope
            </h1>
        </div>
        """,
        unsafe_allow_html=True,
    )


PICTOS_BIO = {
    # Option 1 : Feuille verte épurée
    "feuille_verte": """
    <svg width="20" height="20" viewBox="0 0 24 24" fill="none" xmlns="http://w3.org" style="vertical-align: middle; margin-left: 6px;">
        <path d="M19 4C11 4 5 9.5 5 16.5C5 17.8 5.3 19 5.8 20C6.8 20.5 8 20.8 9.3 20.8C16.3 20.8 21 14.8 21 6.8C21 5.5 20.2 4 19 4Z" fill="#038141"/>
        <path d="M5 19.5C8.5 15 12.5 11.5 17 8.5" stroke="white" stroke-width="2" stroke-linecap="round"/>
    </svg>
    """,
    # Option 2 : Petit macaron carré vert "AB"
    "badge_ab": """
    <svg width="24" height="20" viewBox="0 0 28 22" fill="none" xmlns="http://w3.org" style="vertical-align: middle; margin-left: 6px;">
        <rect x="1" y="1" width="26" height="20" rx="5" fill="#038141"/>
        <text x="14" y="15" text-anchor="middle" fill="white" font-family="Arial, sans-serif" font-weight="900" font-size="11">AB</text>
    </svg>
    """,
    # Option 3 : Jeune pousse bicolore (verts Nutri-Score A et B)
    "pousse_bio": """
    <svg width="20" height="20" viewBox="0 0 24 24" fill="none" xmlns="http://w3.org" style="vertical-align: middle; margin-left: 6px;">
        <path d="M12 20V11" stroke="#038141" stroke-width="2.4" stroke-linecap="round"/>
        <path d="M12 13C12 8.5 15.5 6 20 6C20 10.5 17.5 13 12 13Z" fill="#038141"/>
        <path d="M12 15C12 11 9 8.5 4.5 8.5C4.5 13 7 15 12 15Z" fill="#85BB2F"/>
    </svg>
    """,
}


def picto_bio_html(variante: str = "feuille_verte") -> str:
    """Retourne le SVG du pictogramme Bio"""
    svg = PICTOS_BIO.get(variante, PICTOS_BIO["feuille_verte"])
    return " ".join(svg.split())


# Logo SVG vectoriel pour la page Scanner
LOGO_SCANNER_PAGE = """
<svg width="42" height="42" viewBox="0 0 48 48" fill="none" xmlns="http://w3.org">
    <path d="M14 6H9C7.3 6 6 7.3 6 9V14" stroke="#038141" stroke-width="3.5" stroke-linecap="round"/>
    <path d="M34 6H39C40.7 6 42 7.3 42 9V14" stroke="#038141" stroke-width="3.5" stroke-linecap="round"/>
    <path d="M14 42H9C7.3 42 6 40.7 6 39V34" stroke="#038141" stroke-width="3.5" stroke-linecap="round"/>
    <path d="M34 42H39C40.7 42 42 40.7 42 39V34" stroke="#038141" stroke-width="3.5" stroke-linecap="round"/>
    <rect x="15" y="15" width="3" height="18" rx="1" fill="#1E293B"/>
    <rect x="21" y="15" width="2" height="18" rx="1" fill="#1E293B"/>
    <rect x="26" y="15" width="4" height="18" rx="1" fill="#1E293B"/>
    <rect x="32" y="15" width="2" height="18" rx="1" fill="#1E293B"/>
    <line x1="10" y1="24" x2="38" y2="24" stroke="#E63E11" stroke-width="2.5" stroke-linecap="round"/>
</svg>
""".strip()


# Fonction d'affichage du titre de la page Scanner
def afficher_titre_scanner():
    """Affiche l'en-tête de la page Scanner avec son logo SVG dédié."""
    st.markdown(
        f"""
        <div style="display: flex; align-items: center; gap: 14px; margin-bottom: 18px;">
            <div style="flex-shrink: 0; display: flex; align-items: center;">
                {LOGO_SCANNER_PAGE}
            </div>
            <h1 style="margin: 0; padding: 0; font-size: 2.1rem; font-weight: 800; line-height: 1.2;">
                Scanner une étiquette
            </h1>
        </div>
        """,
        unsafe_allow_html=True,
    )


# Composant centralisé affichant la carte complète d'un produit + son tableau nutritionnel pour 100 g
def afficher_fiche_detaillee(
    item: dict, prefixe_titre: str = "", tableau_deplie: bool = True
):
    """Affiche de façon uniforme la fiche complète d'un produit et ses valeurs nutritionnelles."""
    nom_produit = item.get("nom", "Nom inconnu")
    titre_affiche = f"{prefixe_titre}{nom_produit}" if prefixe_titre else nom_produit
    st.subheader(titre_affiche)

    with st.container(border=True):
        nutriscore = item.get("nutriscore") or item.get("nutriscore")
        st.markdown(badge_score_html(nutriscore), unsafe_allow_html=True)

        st.markdown(f"**Code-barres :** `{item.get('code')}`")
        st.markdown(f"**Rayon :** {item.get('rayon', 'Non renseigné')}")
        st.markdown(f"**Marque :** {item.get('marque') or 'Non renseignée'}")

        if "bio" in item and item["bio"] is not None:
            if item["bio"]:
                st.markdown(
                    f"**Bio :** Oui {picto_bio_html('feuille_verte')}",
                    unsafe_allow_html=True,
                )
            else:
                st.markdown("**Bio :** Non")

        est_incomplet = (
            "Données incomplètes" if item.get("incomplet") else "Fiche complète"
        )
        st.markdown(f"**Qualité des données :** {est_incomplet}")

    valeurs = item.get("valeurs_100g", {})
    if not valeurs:
        st.info("Aucune valeur nutritionnelle disponible pour ce produit.")
    else:
        with st.expander(
            "Valeurs nutritionnelles (pour 100 g)", expanded=tableau_deplie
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
                    "Quantité (100 g)": f"{valeurs[cle]} {unite}"
                    if valeurs.get(cle) is not None
                    else "Non renseigné",
                }
                for cle, nom_affiche, unite in libelles
            ]
            st.dataframe(lignes_tableau, width="stretch", hide_index=True)


# Mapping unique partagé entre l'extraction et le nettoyage des nutriments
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


def extraire_produits(bloc_reponse: dict) -> list[dict]:
    candidats = _extraire_depuis_outils(bloc_reponse.get("appels_outils", []))
    if not candidats:
        candidats = _extraire_depuis_texte(bloc_reponse.get("reponse", ""))
    uniques = {str(p["code"]): p for p in candidats}
    return list(uniques.values())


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


def afficher_prediction_nutriscore(prediction: dict) -> None:
    """Affiche la note Nutri-Score prédite et le détail des probabilités A à E."""
    if not prediction:
        return

    note = str(prediction.get("nutriscore_predit", "?")).upper()
    confiance = float(prediction.get("confiance", 0)) * 100
    probas = prediction.get("probabilites") or {}
    valeurs_approx = prediction.get("valeurs_approximees") or []

    # Extraction de la couleur et de la description depuis votre dictionnaire existant
    couleur, description = COULEURS_NUTRISCORE.get(note, ("#6c757d", "Estimation IA"))

    st.markdown("### Estimation du Nutri-Score")

    col_badge, col_detail = st.columns([1, 3])

    # Badge visuel de la note prédite
    with col_badge:
        st.markdown(
            f"""
            <div style="
                background-color: {couleur};
                color: white;
                border-radius: 14px;
                padding: 18px 10px;
                text-align: center;
                box-shadow: 0 4px 12px rgba(0,0,0,0.15);
            ">
                <div style="font-size: 0.8rem; text-transform: uppercase; letter-spacing: 1px; opacity: 0.9;">Note estimée</div>
                <div style="font-size: 3rem; font-weight: 900; line-height: 1.1; margin: 4px 0;">{note}</div>
                <div style="font-size: 0.85rem; font-weight: 600;">Confiance : {confiance:.1f} %</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    # Barres de probabilités détaillées pour A, B, C, D, E
    with col_detail:
        st.caption(f"**{description}** — Répartition des probabilités par classe :")
        for lettre in ["A", "B", "C", "D", "E"]:
            proba = (
                probas.get(lettre)
                if lettre in probas
                else probas.get(lettre.lower(), 0.0)
            )
            pourcentage = float(proba or 0.0) * 100

            c_lettre, c_barre, c_pct = st.columns([0.5, 4, 1])
            c_lettre.markdown(f"**{lettre}**")
            c_barre.progress(min(max(float(proba or 0.0), 0.0), 1.0))
            c_pct.markdown(f"{pourcentage:.1f} %")

    # Avertissement si des valeurs "<" ont été approximées
    # if valeurs_approx:
    #     cles_formatees = ", ".join(valeurs_approx)
    #     st.caption(
    #         f"*Note : les valeurs lues avec `<` ({cles_formatees}) ont été estimées à la moitié du seuil indiqué.*"
    #     )
