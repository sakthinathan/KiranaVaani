import uuid
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from backend.config import get_settings
from backend.database import db_session, init_db
from backend.models.seed import seed_database
from backend.routes.audio import router as audio_router
from backend.routes.auth import router as auth_router
from backend.routes.broadcasts import router as broadcasts_router
from backend.routes.catalog import router as catalog_router
from backend.routes.documents import router as documents_router
from backend.routes.integrations import router as integrations_router
from backend.routes.lab import router as lab_router
from backend.routes.orders import router as orders_router
from backend.routes.prism import router as prism_router
from backend.routes.translation import router as translation_router
from backend.routes.tts import router as tts_router
from backend.routes.warehouse import router as warehouse_router
from backend.utils.error_handler import SarvamServiceError, sarvam_error_response


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    with db_session() as conn:
        seed_database(conn)
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="KiranaVaani Pro API",
        description="Multilingual AI Voice Commerce Platform powered by Sarvam AI",
        version="0.1.0",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.middleware("http")
    async def add_correlation_id(request: Request, call_next):
        corr_id = request.headers.get("X-Correlation-ID") or uuid.uuid4().hex
        request.state.correlation_id = corr_id
        response = await call_next(request)
        response.headers["X-Correlation-ID"] = corr_id
        return response

    @app.exception_handler(SarvamServiceError)
    async def handle_sarvam_error(request, exc: SarvamServiceError):
        return sarvam_error_response(exc)

    @app.get("/health")
    def health_check():
        with db_session() as conn:
            product_count = conn.execute("SELECT COUNT(*) FROM products").fetchone()[0]
            store_count = conn.execute("SELECT COUNT(*) FROM stores").fetchone()[0]
        return {
            "status": "ok",
            "app": "KiranaVaani Pro",
            "app_env": settings.app_env,
            "demo_mode": settings.demo_mode and not settings.is_production,
            "sarvam_api_key_configured": settings.has_sarvam_key,
            "bulbul_model": "bulbul:v4-pro",
            "database": {
                "products_seeded": product_count,
                "stores_seeded": store_count,
            },
        }

    app.include_router(auth_router)
    app.include_router(tts_router)
    app.include_router(catalog_router)
    app.include_router(documents_router)
    app.include_router(audio_router)
    app.include_router(orders_router)
    app.include_router(prism_router)
    app.include_router(translation_router)
    app.include_router(warehouse_router)
    app.include_router(broadcasts_router)
    app.include_router(lab_router)
    app.include_router(integrations_router)
    return app


app = create_app()
