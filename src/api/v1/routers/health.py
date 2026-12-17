from fastapi import APIRouter
from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    status: str = Field(
        default="ok",
        description="État de disponibilité du serveur API.",
        examples=["ok"],
    )


router = APIRouter()


@router.get(
    "",
    response_model=HealthResponse,
    summary="Vérifier l'état de santé de l'API",
    description="Point de contrôle (healthcheck) public permettant de vérifier que le serveur FastAPI est opérationnel.",
    responses={
        200: {
            "description": "Le serveur API est actif et prêt à recevoir des requêtes.",
            "content": {"application/json": {"example": {"status": "ok"}}},
        }
    },
)
def health_check():
    return HealthResponse(status="ok")
