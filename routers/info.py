from fastapi import APIRouter, HTTPException
import requests
from typing import List

from schemas import AvailableMonth
from utils.date import sync_databases_by_year_sections
from utils.database_manager import DatabaseManager
import os
from dotenv import load_dotenv

load_dotenv()

router = APIRouter(
    prefix="",
    tags=["information"]
)

NOTION_API_KEY = os.getenv("NOTION_API_KEY")
MAIN_PAGE_ID = os.getenv("MAIN_PAGE_ID")
NOTION_VERSION = os.getenv("NOTION_VERSION")


@router.post("/sync-databases")
async def sync_notion_databases():
    if not NOTION_API_KEY or not NOTION_VERSION or not MAIN_PAGE_ID:
        raise HTTPException(
            status_code=500, 
            detail="Variables de entorno NOTION_API_KEY, NOTION_VERSION y MAIN_PAGE_ID son requeridas"
        )
    
    try:
        count = sync_databases_by_year_sections(MAIN_PAGE_ID, NOTION_API_KEY, NOTION_VERSION)
        return {
            "message": f"Sincronizadas {count} bases de datos por año",
            "synced_count": count
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error sincronizando: {str(e)}")


@router.get("/available-months", response_model=List[AvailableMonth])
async def get_available_months():
    """Obtiene los meses y años disponibles en la base de datos"""
    try:
        db_manager = DatabaseManager()
        return db_manager.get_available_months()
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error obteniendo meses disponibles: {str(e)}"
        )


@router.get("/database-info/{database_id}")
async def get_database_info(database_id: str):
    """Obtiene información completa de una base de datos de Notion"""
    
    if not NOTION_API_KEY or not NOTION_VERSION:
        raise HTTPException(
            status_code=500,
            detail="Variables de entorno NOTION_API_KEY y NOTION_VERSION son requeridas"
        )
    
    url = f"https://api.notion.com/v1/databases/{database_id}"
    
    headers = {
        "Authorization": f"Bearer {NOTION_API_KEY}",
        "Notion-Version": NOTION_VERSION
    }
    
    response = requests.get(url, headers=headers)
    
    if response.status_code != 200:
        raise HTTPException(
            status_code=response.status_code,
            detail=f"Error de Notion: {response.text}"
        )
    
    db_data = response.json()
    properties = db_data.get('properties', {})
    property_summary = {
        name: prop.get('type') for name, prop in properties.items()
    }
    
    db_manager = DatabaseManager()
    local_info = db_manager.get_database_info(database_id)
    
    return {
        "database_id": database_id,
        "local_mapping": local_info.model_dump() if local_info else None,
        "title": db_data.get('title', [{}])[0].get('plain_text', 'N/A'),
        "properties": property_summary,
        "notion_data": db_data
    }