from fastapi import FastAPI
from contextlib import asynccontextmanager
import os
from dotenv import load_dotenv
import fastapi_swagger_dark as fsd

from routers import files, info
from utils.date import sync_databases_by_year_sections

load_dotenv()

NOTION_API_KEY = os.getenv("NOTION_API_KEY")
MAIN_PAGE_ID = os.getenv("MAIN_PAGE_ID")
NOTION_VERSION = os.getenv("NOTION_VERSION")


@asynccontextmanager
async def lifespan(app: FastAPI):

    if not NOTION_API_KEY or not NOTION_VERSION or not MAIN_PAGE_ID:
        print("Advertencia: Variables de entorno NOTION_API_KEY, NOTION_VERSION y MAIN_PAGE_ID no están configuradas. Algunas funcionalidades pueden fallar.")
        yield
        return
        
    try:
        sync_count = sync_databases_by_year_sections(MAIN_PAGE_ID, NOTION_API_KEY, NOTION_VERSION)
        print(f"Startup: Sincronizadas {sync_count} bases de datos por secciones de año")
    except Exception as e:
        print(f"Error en startup sync: {e}")
    
    yield
    
    print("Shutdown: Limpiando recursos")


app = FastAPI(
    title="Notion Finance Uploader",
    description="API para cargar datos financieros desde Excel a Notion con detección automática de columnas",
    version="2.0.0",
    lifespan=lifespan
)

app.include_router(files.router, prefix="/api", tags=["files"])
app.include_router(info.router, prefix="/api", tags=["info"])
fsd.install(app, path="/docs")

@app.get("/")
def root():
    return {
        "message": "Notion Finance Uploader API v2.0.0",
        "status": "active",
        "endpoints": {
            "analyze_excel": "/api/analyze-excel",
            "upload_finance_data": "/api/upload-finance-data",
            "sync_databases": "/api/sync-databases", 
            "available_months": "/api/available-months",
            "database_info": "/api/database-info/{database_id}"
        },
        "features": [
            "Detección automática de columnas",
            "Validación de fechas por mes/año",
            "Soporte para formato de moneda chilena (CLP)",
            "Sincronización con estructura de años en Notion",
            "Arquitectura modular con routers especializados"
        ]
    }