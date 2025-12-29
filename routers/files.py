from fastapi import APIRouter, UploadFile, File, HTTPException
import pandas as pd
import io
import os
from dotenv import load_dotenv

from utils.excel import ExcelAnalyzer
from utils.currency import CurrencyFormatter
from utils.date import DateValidator
from utils.notion_helper import NotionPropertiesBuilder
from utils.database_manager import DatabaseManager
from utils.utils import get_existing_transactions

load_dotenv()

router = APIRouter(
    prefix="",
    tags=["files"]
)

NOTION_API_KEY = os.getenv("NOTION_API_KEY")
NOTION_VERSION = os.getenv("NOTION_VERSION")

excel_analyzer = ExcelAnalyzer()
currency_formatter = CurrencyFormatter()
date_validator = DateValidator()
notion_builder = NotionPropertiesBuilder()
db_manager = DatabaseManager()


def create_notion_page(properties: dict, database_id: str):
    import requests
    
    url = "https://api.notion.com/v1/pages"
    
    headers = {
        "Authorization": f"Bearer {NOTION_API_KEY}",
        "Content-Type": "application/json",
        "Notion-Version": NOTION_VERSION
    }
    
    data = {
        "parent": {"database_id": database_id},
        "properties": properties
    }
    
    response = requests.post(url, headers=headers, json=data)
    
    if response.status_code != 200:
        raise HTTPException(
            status_code=response.status_code,
            detail=f"Error de Notion: {response.text}"
        )
    
    return response.json()


@router.post("/analyze-excel")
async def analyze_excel_structure(file: UploadFile = File(...)):
    if not file.filename or not file.filename.endswith(('.xls', '.xlsx')):
        raise HTTPException(
            status_code=400,
            detail="Solo se aceptan archivos .xls o .xlsx"
        )
    
    try:
        contents = await file.read()
        
        try:
            df = pd.read_excel(io.BytesIO(contents), engine='openpyxl')
        except:
            df = pd.read_excel(io.BytesIO(contents), engine='xlrd')
        
        if df.empty:
            raise HTTPException(
                status_code=400,
                detail="El archivo está vacío"
            )
        
        analysis = excel_analyzer.analyze_structure(df)
        
        return {
            "filename": file.filename,
            "total_rows": len(df),
            "columns": df.columns.tolist(),
            "detected_columns": analysis["detected_columns"],
            "suggested_mapping": analysis["suggested_mapping"],
            "sample_data": excel_analyzer.clean_dataframe_for_json(df.head(3)).to_dict(orient='records')
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error analizando el archivo: {str(e)}"
        )


@router.post("/upload-finance-data")
async def upload_finance_data(
    file: UploadFile = File(...),
    year: int = 2025,
    month: int = 10,
    skip_duplicates: bool = True
):

    if not NOTION_API_KEY or not NOTION_VERSION:
        raise HTTPException(
            status_code=500,
            detail="Variables de entorno NOTION_API_KEY y NOTION_VERSION son requeridas"
        )
    
    database_id = db_manager.get_database_id_for_month(year, month)
    
    if not database_id:
        raise HTTPException(
            status_code=404,
            detail=f"No se encontró base de datos para {month}/{year}"
        )
    
    if not file.filename or not file.filename.endswith(('.xls', '.xlsx')):
        raise HTTPException(
            status_code=400,
            detail="Solo se aceptan archivos .xls o .xlsx"
        )
    
    try:
        contents = await file.read()
        
        try:
            df = pd.read_excel(io.BytesIO(contents), engine='openpyxl')
        except:
            df = pd.read_excel(io.BytesIO(contents), engine='xlrd')
        
        if df.empty:
            raise HTTPException(
                status_code=400,
                detail="El archivo está vacío"
            )
        
        column_mapping = excel_analyzer.create_column_mapping(df)
        
        required_mappings = ['fecha', 'descripcion']
        missing_mappings = []
        
        for req in required_mappings:
            if req not in column_mapping:
                missing_mappings.append(req)
            elif column_mapping[req] not in df.columns:
                missing_mappings.append(f"{req} (columna '{column_mapping[req]}' no existe)")
        
        if missing_mappings:
            available_columns = df.columns.tolist()
            raise HTTPException(
                status_code=400,
                detail=f"Faltan mapeos requeridos: {', '.join(missing_mappings)}. "
                       f"Columnas disponibles: {', '.join(available_columns)}. "
                       f"Usa el endpoint /analyze-excel para obtener sugerencias automáticas."
            )
        
        if not date_validator.validate_excel_dates_match_month(df, column_mapping, year, month):
            raise HTTPException(
                status_code=400,
                detail=f"Las fechas del Excel no coinciden con {month}/{year}"
            )
        
        # Ordenar DataFrame por fecha para insertar desde el primer día hacia adelante
        fecha_col = column_mapping.get('fecha')
        if fecha_col and fecha_col in df.columns:
            # Convertir la columna de fecha a datetime para ordenar correctamente
            # Usar dayfirst=True para fechas en formato dd-mm-yyyy y suprimir warnings
            df['_temp_date'] = pd.to_datetime(df[fecha_col], errors='coerce', dayfirst=True)
            # Ordenar en orden DESCENDENTE porque Notion muestra entradas más recientes primero
            # Esto hará que las fechas más tardías se inserten primero, apareciendo al final en Notion
            df = df.sort_values('_temp_date', ascending=False).drop('_temp_date', axis=1)
        
        existing_transactions = []
        if skip_duplicates:
            existing_transactions = get_existing_transactions(NOTION_API_KEY, database_id, NOTION_VERSION)
        
        results = []
        errors = []
        skipped = []
        
        for row_num, (index, row) in enumerate(df.iterrows()):
            try:
                fecha_col = column_mapping.get('fecha')
                desc_col = column_mapping.get('descripcion')
                
                if not fecha_col or not desc_col:
                    continue
                    
                if pd.isna(row[fecha_col]) and pd.isna(row[desc_col]):
                    continue
                
                monto_col = column_mapping.get('monto')
                if monto_col and monto_col in row.index:
                    monto = currency_formatter.clean_currency_value(row.get(monto_col, 0))
                else:
                    cargo_col = column_mapping.get('cargo')
                    abono_col = column_mapping.get('abono')
                    cargo = currency_formatter.clean_currency_value(row.get(cargo_col, 0)) if cargo_col else 0
                    abono = currency_formatter.clean_currency_value(row.get(abono_col, 0)) if abono_col else 0
                    monto = -cargo if cargo > 0 else abono
                
                fecha = date_validator.parse_date(row.get(fecha_col))
                descripcion = str(row.get(desc_col, '')).strip()
                
                if skip_duplicates and date_validator.is_duplicate(fecha, descripcion, monto, existing_transactions):
                    skipped.append({
                        "row": row_num + 1,
                        "fecha": str(row[fecha_col]),
                        "descripcion": descripcion[:50],
                        "monto": monto,
                        "status": "skipped"
                    })
                    continue
                
                properties = notion_builder.build_properties(row, column_mapping, database_id, NOTION_API_KEY, NOTION_VERSION)
                result = create_notion_page(properties, database_id)
                
                results.append({
                    "row": row_num + 1,
                    "fecha": str(row[fecha_col]),
                    "descripcion": descripcion[:50],
                    "status": "success",
                    "notion_page_id": result['id']
                })
            except Exception as e:
                fecha_col = column_mapping.get('fecha', 'N/A')
                desc_col = column_mapping.get('descripcion', 'N/A')
                errors.append({
                    "row": row_num + 1,
                    "fecha": str(row.get(fecha_col, 'N/A')),
                    "descripcion": str(row.get(desc_col, 'N/A'))[:50],
                    "status": "error",
                    "message": str(e)
                })
        
        return {
            "message": f"Procesadas {len(results)} transacciones nuevas",
            "total_rows": len(df),
            "successful": len(results),
            "skipped": len(skipped),
            "failed": len(errors),
            "month_year": f"{month}/{year}",
            "database_id": database_id,
            "column_mapping_used": column_mapping,
            "results": results[:10],
            "skipped_transactions": skipped[:5] if skipped else None,
            "errors": errors if errors else None
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error procesando el archivo: {str(e)}"
        )