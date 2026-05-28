from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from backend.app.routers import auth, companies, problems, frontend_api

from backend.app.config import settings

app = FastAPI(
    title="LeetCode Premium Company-wise Questions Tracker API",
    description="A high-performance FastAPI backend to track solved company-wise LeetCode premium questions.",
    version="1.0.0"
)

# CORS Configuration
# Crucial for HTTP-Only Cookie based auth:
# 1. allow_credentials MUST be True.
# 2. allow_origins cannot contain wildcards ("*") when credentials are enabled.
origins = [o.strip() for o in settings.ALLOWED_ORIGINS.split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register Routers
app.include_router(frontend_api.router)  # Bare /companies, /problems, /attempts, /stats at root
app.include_router(auth.router)
app.include_router(companies.router)
app.include_router(problems.router)

@app.get("/")
def read_root():
    return {
        "app": "LeetCode Premium Questions Tracker API",
        "status": "online",
        "documentation": "/docs"
    }

