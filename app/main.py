from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse

from app import models  # noqa: F401
from app.core.config import get_settings
from app.core.exceptions import BusinessError, business_error_handler, validation_error_handler
from app.routers import catalog, fans, screenings

settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
    description="API REST para curadoria, agenda e reservas de sessoes de anime do BerkRider.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.add_exception_handler(BusinessError, business_error_handler)
app.add_exception_handler(RequestValidationError, validation_error_handler)

app.include_router(catalog.router)
app.include_router(fans.router)
app.include_router(screenings.router)


@app.get("/health", tags=["health"])
def health() -> dict[str, str]:
    return {"status": "ok", "app": settings.app_name}


@app.get("/adminer", include_in_schema=False)
def adminer() -> RedirectResponse:
    return RedirectResponse(url="http://localhost:8080")
