from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.responses import RedirectResponse
from src.api.core.config import settings
from src.api.core.errors import register_exception_handlers
from src.api.v1.router import router
from src.assistant_langchain.outils import CatalogueOutils
import time
from fastapi import Request

def create_app() -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        app.state.outils = CatalogueOutils()
        app.state.df = app.state.outils.df.copy()
        print("Assistant LangChain prêt !")
        
        yield  # L'API tourne et répond aux requêtes
        
        print("Arrêt de l'assistant LangChain.")

    app = FastAPI(title=settings.PROJECT_NAME, lifespan=lifespan)

    # Décorateur qui enregistre la fonction comme un intermédiaire.
    # Toutes les requêtes HTTP traverseront cette fonction à l'aller et au retour
    @app.middleware("http")
    async def mesurer_latence_middleware(request: Request, call_next):
        debut = time.perf_counter()
        response = await call_next(request)
        duree_ms = round((time.perf_counter() - debut) * 1000, 2)
        response.headers["X-Process-Time-Ms"] = str(duree_ms)
        print(f"[LATENCE] {request.method} {request.url.path} -> {response.status_code} ({duree_ms} ms)")
        return response

    register_exception_handlers(app)

    @app.get("/", include_in_schema=False)
    def root():
        return RedirectResponse(url="/docs")

    app.include_router(router, prefix=settings.API_V1_STR)

    return app

app = create_app()
