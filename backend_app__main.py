import os
from pathlib import Path
from dotenv import load_dotenv
from fastapi import APIRouter, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from backend_app_api_v1__analytics import router as analytics_router
from backend_app_api_v1__assistant import router as assistant_router
from backend_app_api_v1__auth import router as auth_router
from datasets import router as datasets_router
from backend_app_api_v1__health import router as health_router
from session import init_db

# Load environment variables from root .env and optional backend/.env
_backend_dir = Path(__file__).resolve().parent.parent
for _candidate_env in [_backend_dir.parent / ".env", _backend_dir / ".env"]:
    if _candidate_env.exists():
        load_dotenv(dotenv_path=_candidate_env)


def _setup_cors(app: FastAPI) -> None:
    """Configure CORS for local dev and deployed frontend origins."""
    raw_origins = os.getenv(
        "CORS_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000",
    )
    origins = [origin.strip() for origin in raw_origins.split(",") if origin.strip()]
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins if origins else ["*"],
        allow_origin_regex=r"https://.*\.vercel\.app",
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )


def create_app() -> FastAPI:
    """FastAPI application factory for GenBI backend."""
    # Initialize SQLite database schema and migrations
    init_db()

    app = FastAPI(
        title="GenBI API",
        description="Generative AI-Powered Business Intelligence and Decision Support Assistant Backend API",
        version="1.0.0",
        docs_url="/docs",
        redoc_url="/redoc",
    )

    # Attach CORS middleware
    _setup_cors(app)

    # Mount /api/auth and /api/datasets routers directly
    app.include_router(auth_router, prefix="/api/auth", tags=["Authentication"])
    app.include_router(datasets_router, prefix="/api/datasets", tags=["Datasets"])

    # Mount versioned API routes (/api/v1/...)
    api_v1_router = APIRouter(prefix="/api/v1")
    api_v1_router.include_router(health_router, prefix="", tags=["Health"])
    api_v1_router.include_router(auth_router, prefix="/auth", tags=["Authentication"])
    api_v1_router.include_router(datasets_router, prefix="/datasets", tags=["Datasets"])
    api_v1_router.include_router(analytics_router, prefix="/analytics", tags=["Analytics"])
    api_v1_router.include_router(assistant_router, prefix="/assistant", tags=["Assistant"])
    app.include_router(api_v1_router)

    @app.get("/", tags=["Root"])
    def root():
        return {
            "message": "Welcome to GenBI API – Generative AI-Powered Business Intelligence",
            "version": "1.0.0",
            "docs": "/docs",
            "health": "/api/v1/health",
            "endpoints": {
                "auth": "/api/auth",
                "datasets": "/api/datasets",
            },
        }

    return app


app = create_app()
