"""Health-check endpoint."""

from fastapi import APIRouter


router = APIRouter(tags=["health"])


@router.get("/health")
def health_check() -> dict[str, str]:
    """Return the current backend service status."""

    return {"status": "ok", "message": "STOCKSENSE AI backend is running"}
