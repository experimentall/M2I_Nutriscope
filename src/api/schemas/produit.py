from typing import Dict, List, Optional
from pydantic import BaseModel, Field, field_validator

def valider_code_barres(code: str) -> str:
    code_clean = code.strip().replace(" ", "")

    if not code_clean.isdigit():
        raise ValueError("Le code produit doit contenir uniquement des chiffres.")
    
    return code_clean


class ProduitResponse(BaseModel):
    code: str = Field(..., description="Code-barres EAN du produit", examples=["3017620422003"])
    nom: str = Field(..., description="Nom commercial du produit", examples=["Pâte à tartiner noisettes"])
    marque: Optional[str] = Field(None, description="Marque du produit", examples=["Nutella"])
    rayon: str = Field(..., description="Catégorie ou rayon alimentaire", examples=["Pâtes à tartiner"])
    nutriscore: Optional[str] = Field(None, description="Note Nutri-Score (A à E)", examples=["E"])
    bio: bool = Field(False, description="Indique si le produit est certifié bio")
    incomplet: bool = Field(False, description="Indique si les données nutritionnelles sont incomplètes")
    valeurs_100g: Dict[str, Optional[float]] = Field(
        default_factory=dict,
        description="Valeurs nutritionnelles pour 100 g (kcal, lipides, satures, sucres, sel, fibres, proteines)",
    )

    @field_validator("code")
    @classmethod
    def check_code(cls, value: str) -> str:
        return valider_code_barres(value)


class ScoreResponse(BaseModel):
    code: str = Field(..., description="Code-barres EAN du produit", examples=["3017620422003"])
    nom: str = Field(..., description="Nom commercial du produit", examples=["Pâte à tartiner noisettes"])
    marque: Optional[str] = Field(None, description="Marque du produit", examples=["Nutella"])
    rayon: str = Field(..., description="Catégorie ou rayon alimentaire", examples=["Pâtes à tartiner"])
    nutriscore: Optional[str] = Field(
        None,
        description="Note Nutri-Score (A, B, C, D, E) ou null si non calculable",
        examples=["E"],
    )
    bio: bool = Field(False, description="Indique si le produit est certifié bio")

    @field_validator("code")
    @classmethod
    def check_code(cls, value: str) -> str:
        return valider_code_barres(value)


class SubstitutResponse(BaseModel):
    code: str = Field(..., description="Code-barres EAN du produit", examples=["3017620422003"])
    nom: str = Field(..., description="Nom commercial du produit", examples=["Pâte à tartiner noisettes"])
    marque: Optional[str] = Field(None, description="Marque du produit", examples=["Nutella"])
    rayon: str = Field(..., description="Catégorie ou rayon alimentaire", examples=["Pâtes à tartiner"])
    nutriscore: Optional[str] = Field(None, description="Note Nutri-Score (A à E)", examples=["B"])
    bio: bool = Field(False, description="Indique si le produit est certifié bio")
    incomplet: bool = Field(False, description="Indique si les données nutritionnelles sont incomplètes")
    valeurs_100g: Dict[str, Optional[float]] = Field(
        default_factory=dict,
        description="Valeurs nutritionnelles pour 100 g (kcal, lipides, satures, sucres, sel, fibres, proteines)",
    )

    @field_validator("code")
    @classmethod
    def check_code(cls, value: str) -> str:
        return valider_code_barres(value)


class ScanMesures(BaseModel):
    modele: str = Field(..., description="Nom du modèle de vision utilisé")
    latence_s: float = Field(..., description="Temps d'inférence en secondes")
    tokens_entree: int = Field(0, description="Tokens consommés en entrée")
    tokens_sortie: int = Field(0, description="Tokens générés en sortie")


class ScanResponse(BaseModel):
    identifiant: str = Field(..., description="Code-barres EAN ou nom du produit extrait de l'image", examples=["3017620422003"])
    est_code_barres: bool = Field(..., description="True si l'identifiant est un code-barres numérique, False si c'est un nom")
    fiche_catalogue: Optional[ProduitResponse] = Field(None, description="Fiche produit si trouvée dans le catalogue par code-barres")
    mesures: ScanMesures
