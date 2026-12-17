from pydantic import BaseModel, Field, field_validator


def valider_code_barres(code: str) -> str:
    code_clean = code.strip().replace(" ", "")

    if not code_clean.isdigit():
        raise ValueError("Le code produit doit contenir uniquement des chiffres.")

    return code_clean


class ProduitResponse(BaseModel):
    code: str = Field(
        ..., description="Code-barres EAN du produit", examples=["2000000151282"]
    )
    nom: str = Field(
        ...,
        description="Nom commercial du produit",
        examples=["KING FUSION AU NUTELLA"],
    )
    marque: str | None = Field(
        None, description="Marque du produit", examples=["Burger King"]
    )
    rayon: str = Field(
        ...,
        description="Catégorie ou rayon alimentaire",
        examples=["Produits laitiers"],
    )
    nutriscore: str | None = Field(
        None, description="Note Nutri-Score (A à E)", examples=["D"]
    )
    bio: bool = Field(False, description="Indique si le produit est certifié bio")
    incomplet: bool = Field(
        False, description="Indique si les données nutritionnelles sont incomplètes"
    )
    valeurs_100g: dict[str, float | None] = Field(
        default_factory=dict,
        description="Valeurs nutritionnelles pour 100 g (kcal, lipides, satures, sucres, sel, fibres, proteines)",
    )

    @field_validator("code")
    @classmethod
    def check_code(cls, value: str) -> str:
        return valider_code_barres(value)


class ScoreResponse(BaseModel):
    code: str = Field(
        ..., description="Code-barres EAN du produit", examples=["2000000151282"]
    )
    nom: str = Field(
        ...,
        description="Nom commercial du produit",
        examples=["KING FUSION AU NUTELLA"],
    )
    marque: str | None = Field(
        None, description="Marque du produit", examples=["Burger King"]
    )
    rayon: str = Field(
        ...,
        description="Catégorie ou rayon alimentaire",
        examples=["Produits laitiers"],
    )
    nutriscore: str | None = Field(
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
    code: str = Field(
        ..., description="Code-barres EAN du produit", examples=["2000000151282"]
    )
    nom: str = Field(
        ...,
        description="Nom commercial du produit",
        examples=["KING FUSION AU NUTELLA"],
    )
    marque: str | None = Field(
        None, description="Marque du produit", examples=["Burger King"]
    )
    rayon: str = Field(
        ...,
        description="Catégorie ou rayon alimentaire",
        examples=["Produits laitiers"],
    )
    nutriscore: str | None = Field(
        None, description="Note Nutri-Score (A à E)", examples=["D"]
    )
    bio: bool = Field(False, description="Indique si le produit est certifié bio")
    incomplet: bool = Field(
        False, description="Indique si les données nutritionnelles sont incomplètes"
    )
    valeurs_100g: dict[str, float | None] = Field(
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
    statut: str = Field(
        ..., description="Mode de détection : 'code', 'nom' ou 'nutriments'"
    )
    identifiant: str = Field(..., description="Code-barres ou nom du produit extrait")
    est_code_barres: bool = Field(
        False, description="True si l'identifiant est un code-barres"
    )
    fiche_catalogue: ProduitResponse | None = None
    nutriments: dict[str, float | None] = Field(default_factory=dict)
    prediction_nutriscore: dict | None = None
    mesures: ScanMesures
