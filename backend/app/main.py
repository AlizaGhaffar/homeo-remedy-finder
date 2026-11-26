"""FastAPI application entry point (JSON API only)."""

from fastapi import APIRouter, FastAPI

from app.api import repertory


def create_app() -> FastAPI:
    """Build the FastAPI app with all routers under /api."""
    app = FastAPI(
        title="Homeopathy Repertorization API",
        version="0.1.0",
        description="Deterministic Kent repertorization. Decision support only; "
        "the doctor makes the prescription.",
    )
    api = APIRouter(prefix="/api")
    api.include_router(repertory.router)

    @api.get("/health", tags=["health"])
    def health() -> dict[str, str]:
        return {"status": "ok"}

    app.include_router(api)
    return app


app = create_app()
