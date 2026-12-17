from fastapi import APIRouter, Depends

from src.api.core.security import get_current_user
from src.api.v1.routers import assistant, auth, health, produit

router = APIRouter()

router.include_router(health.router, prefix="/health", tags=["Health"])
router.include_router(auth.router, prefix="/auth", tags=["Auth"])
router.include_router(
    produit.router,
    prefix="/produits",
    tags=["Produits"],
    dependencies=[Depends(get_current_user)],
)
router.include_router(
    assistant.router,
    prefix="/assistant",
    tags=["Assistant"],
    dependencies=[Depends(get_current_user)],
)
