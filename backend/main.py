from fastapi import FastAPI

app = FastAPI(
    title="H-POP API",
    description="Backend API for Haitian Pop & Entertainment",
    version="0.1.0",
    docs_url="/docs",
    redoc_url="/redoc"
)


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


# ==========================================================
# ROUTERS - TO BE IMPLEMENTED
# ==========================================================

# app.include_router(candidates.router)
# app.include_router(payments.router)
# app.include_router(media.router)
# app.include_router(auth.router)