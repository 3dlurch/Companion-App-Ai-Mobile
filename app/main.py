from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from contextlib import asynccontextmanager
from starlette.requests import Request

from app.database import create_db_and_tables
from app.routers import notes, time_tracking, export, upload, settings

# Templates und Static Files Setup
templates = Jinja2Templates(directory="app/templates")

from app.models import Setting
from sqlmodel import Session
from app.database import engine
import os

# Lifecycle Manager
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: DB erstellen
    create_db_and_tables()
    
    # Settings Migration removed as requested (back to .env for Notion)
    
    # --- DIAGNOSE START ---
    print("\n=== COMPANION APP STARTUP DIAGNOSTICS ===")
    
    # 1. Environment Variables Check
    env_keys = [
        "NOTION_API_KEY_IDEEN", 
        "NOTION_PAGE_IDEEN", 
        "NOTION_API_KEY_MITTEILUNGEN", 
        "NOTION_PAGE_MITTEILUNGEN"
    ]
    for k in env_keys:
        val = os.getenv(k)
        status = f"OK ({len(val)} chars)" if val else "MISSING"
        print(f"ENV {k}: {status}")

    # 2. Database Settings Check
    with Session(engine) as session:
        caddy_setting = session.get(Setting, "caddy_container_name")
        caddy_val = caddy_setting.value if caddy_setting else "NOT SET (default: caddy)"
        print(f"DB SETTING 'caddy_container_name': {caddy_val}")

    # 3. Docker Client Check
    try:
        import subprocess
        docker_ver = subprocess.run(["docker", "--version"], capture_output=True, text=True)
        if docker_ver.returncode == 0:
            print(f"DOCKER BINARY: {docker_ver.stdout.strip()}")
        else:
            print(f"DOCKER BINARY LOGIC ERROR: {docker_ver.stderr}")
    except Exception as e:
        print(f"DOCKER BINARY MISSING/ERROR: {e}")
        
    print("=== DIAGNOSTICS END ===\n")
    # --- DIAGNOSE END ---

    print("Database initialized.")
    yield
    print("Companion App shutting down...")

app = FastAPI(
    title="Personal Companion App",
    description="Backend für Personal Companion",
    version="0.1.0",
    lifespan=lifespan
)

# Static Files mounten
app.mount("/static", StaticFiles(directory="app/static"), name="static")

# CORS
origins = ["*"]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Router einbinden
app.include_router(notes.router)
app.include_router(time_tracking.router)
app.include_router(export.router)
app.include_router(upload.router)
app.include_router(settings.router)


@app.get("/")
async def root(request: Request):
    # Render Frontend
    return templates.TemplateResponse("index.html", {"request": request})

@app.get("/health")
async def health_check():
    return {"status": "ok"}

@app.get("/settings")
async def settings_page(request: Request):
    return templates.TemplateResponse("settings.html", {"request": request})
