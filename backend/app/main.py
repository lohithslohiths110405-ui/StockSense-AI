"""FastAPI application entry point."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes.health import router as health_router
from app.api.routes.predictions import router as predictions_router
from app.api.routes.auth import router as auth_router
from app.api.routes.watchlists import router as watchlists_router
from app.api.routes.prediction_history import router as prediction_history_router
from app.api.routes.stocks import router as stocks_router
from app.core.config import settings


def _allowed_origins() -> list[str]:
    """Return configured CORS origins without duplicates or blank entries."""

    origins = [settings.frontend_url, *settings.cors_origins.split(",")]
    return list(dict.fromkeys(origin.strip() for origin in origins if origin.strip()))


LOCAL_DEVELOPMENT_ORIGINS = {
    "http://localhost:5173",
    "http://127.0.0.1:5173",
}


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="Backend API for the STOCKSENSE AI platform.",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        origin
        for origin in _allowed_origins()
        if origin in LOCAL_DEVELOPMENT_ORIGINS or origin.startswith("https://")
    ],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Accept", "Authorization", "Content-Type", "X-Requested-With"],
)

app.include_router(health_router, prefix="/api")
app.include_router(predictions_router, prefix="/api")
app.include_router(auth_router, prefix="/api")
app.include_router(watchlists_router, prefix="/api")
app.include_router(prediction_history_router, prefix="/api")
app.include_router(stocks_router, prefix="/api")


@app.get("/", tags=["root"])
def root() -> dict[str, str]:
    """Return a basic service status response."""

    return {"status": "ok", "message": "STOCKSENSE AI backend is running"}
