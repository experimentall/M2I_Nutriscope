from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse


class ProduitNotFoundError(Exception):
    def __init__(self, code: str):
        self.code = code


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(ProduitNotFoundError)
    async def produit_not_found_handler(request: Request, exc: ProduitNotFoundError):
        return JSONResponse(
            status_code=404,
            content={
                "detail": f"Le produit avec le code '{exc.code}' est introuvable."
            },
        )


from pydantic import BaseModel, Field


class ErrorResponse(BaseModel):
    detail: str = Field(
        ...,
        description="Message explicatif de l'erreur métier ou technique.",
    )
