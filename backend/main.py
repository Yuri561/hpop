from contextlib import asynccontextmanager

from fastapi import FastAPI

from config.config import settings
from routers import candidates_routes, media, payment_proofs, payments
from start.env_guards import validate_startup_settings
from start.observability import RequestIDMiddleware


@asynccontextmanager
async def lifespan(_app: FastAPI):
    validate_startup_settings(settings)
    yield


app = FastAPI(
    title="H-POP API",
    description="Backend API for Haitian Pop & Entertainment",
    version="0.1.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

app.add_middleware(RequestIDMiddleware)


# ==========================================================
# ROOT ENDPOINT
# ==========================================================

@app.get("/", tags=["System"])
def root():
    return {
        "message": "Welcome to the H-POP API",
        "version": "0.1.0",
        "status": "development"
    }


# ==========================================================
# HEALTH CHECK
# ==========================================================

@app.get("/health", tags=["System"])
def health_check():
    return {
        "status": "healthy",
        "service": "H-POP Backend"
    }


app.include_router(candidates_routes.router)
app.include_router(media.router)
app.include_router(payments.router)
app.include_router(payment_proofs.router)

# ==========================================================
# ROUTERS - TO BE IMPLEMENTED
# ==========================================================

# app.include_router(auth.router)
