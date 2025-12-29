import pandas as pd
from datetime import datetime
from typing import List, Dict, Optional
import re
from database.models import DatabaseMapping, get_db


class DateValidator:
    """Clase especializada en validación y conversión de fechas"""
    
    def __init__(self):
        self.date_formats = [
            "%d-%m-%Y",
            "%d/%m/%Y", 
            "%Y-%m-%d",
        ]
    
    def parse_date(self, date_value) -> str:
        """Convierte un valor de fecha a formato ISO"""
        if pd.isna(date_value):
            return datetime.now().strftime("%Y-%m-%d")
        
        if isinstance(date_value, datetime):
            return date_value.strftime("%Y-%m-%d")
        
        date_str = str(date_value).strip()
        
        for fmt in self.date_formats:
            try:
                parsed_date = datetime.strptime(date_str, fmt)
                return parsed_date.strftime("%Y-%m-%d")
            except ValueError:
                continue
        
        try:
            parsed_date = pd.to_datetime(date_value)
            return parsed_date.strftime("%Y-%m-%d")
        except:
            return datetime.now().strftime("%Y-%m-%d")
    
    def validate_excel_dates_match_month(self, df: pd.DataFrame, column_mapping: dict, year: int, month: int) -> bool:
        """Valida que las fechas del Excel correspondan al mes y año especificados"""
        fecha_col = column_mapping.get('fecha', 'Fecha')
        
        for _, row in df.head(10).iterrows():
            date_value = row.get(fecha_col)
            if not date_value or str(date_value).strip() == '':
                continue
                
            try:
                if isinstance(date_value, datetime):
                    parsed_date = date_value
                else:
                    date_str = str(date_value).strip()
                    parsed_date = None
                    
                    for fmt in self.date_formats:
                        try:
                            parsed_date = datetime.strptime(date_str, fmt)
                            break
                        except ValueError:
                            continue
                    
                    if not parsed_date:
                        continue
                
                if parsed_date.year == year and parsed_date.month == month:
                    return True
            except:
                continue
        
        return False
    
    def is_duplicate(self, fecha: str, descripcion: str, monto: float, existing_transactions: List[Dict]) -> bool:
        """Verifica si una transacción es duplicada"""
        for transaction in existing_transactions:
            if (transaction['fecha'] == fecha and 
                transaction['descripcion'] == descripcion and 
                abs(transaction['monto'] - monto) < 0.01):
                return True
        return False


class DateBasedSyncManager:
    """Clase especializada en sincronización de bases de datos por fechas"""
    
    def __init__(self):
        self.months = {
            'january': 1, 'february': 2, 'march': 3, 'april': 4, 'may': 5, 'june': 6,
            'july': 7, 'august': 8, 'september': 9, 'october': 10, 'november': 11, 'december': 12,
            'enero': 1, 'febrero': 2, 'marzo': 3, 'abril': 4, 'mayo': 5, 'junio': 6,
            'julio': 7, 'agosto': 8, 'septiembre': 9, 'octubre': 10, 'noviembre': 11, 'diciembre': 12
        }
    
    def get_databases_by_year_section(self, page_id: str, api_key: str, version: str) -> List[Dict]:
        """Obtiene bases de datos organizadas por secciones de año"""
        import requests
        
        url = f"https://api.notion.com/v1/blocks/{page_id}/children"
        
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json", 
            "Notion-Version": version
        }
        
        response = requests.get(url, headers=headers)
        
        if response.status_code != 200:
            return []
        
        data = response.json()
        databases = []
        current_year = None
        
        for block in data.get('results', []):
            if block.get('type') == 'heading_1':
                heading_text = ""
                rich_text = block.get('heading_1', {}).get('rich_text', [])
                for text in rich_text:
                    heading_text += text.get('plain_text', '')
                
                year_match = re.search(r'20\d{2}', heading_text)
                if year_match:
                    current_year = int(year_match.group())
            
            elif block.get('type') == 'child_database':
                if current_year:
                    db_id = block.get('id', '').replace('-', '')
                    title = block.get('child_database', {}).get('title', '')
                    
                    month = self._extract_month_from_title(title)
                    if month:
                        databases.append({
                            'id': db_id,
                            'title': title,
                            'year': current_year,
                            'month': month
                        })
            
            elif block.get('type') == 'paragraph':
                rich_text = block.get('paragraph', {}).get('rich_text', [])
                for text in rich_text:
                    if text.get('type') == 'text' and text.get('text', {}).get('link'):
                        link_url = text['text']['link']['url']
                        if 'notion.so' in link_url:
                            db_id = self._extract_database_id_from_url(link_url)
                            if db_id and current_year:
                                title = text['text']['content']
                                month = self._extract_month_from_title(title)
                                if month:
                                    databases.append({
                                        'id': db_id,
                                        'title': title,
                                        'year': current_year,
                                        'month': month
                                    })
        
        return databases
    
    def _extract_database_id_from_url(self, url: str) -> Optional[str]:
        """Extrae el ID de base de datos de una URL de Notion"""
        pattern = r'([a-f0-9]{32})'
        match = re.search(pattern, url)
        return match.group(1) if match else None
    
    def _extract_month_from_title(self, title: str) -> Optional[int]:
        """Extrae el número de mes del título"""
        title_lower = title.lower()
        
        for month_name, month_num in self.months.items():
            if month_name in title_lower:
                return month_num
        
        return None


# Funciones de compatibilidad (deprecadas, usar las clases)
def get_databases_by_year_section(page_id: str, api_key: str, version: str) -> List[Dict]:
    """Función de compatibilidad - usar DateBasedSyncManager en su lugar"""
    sync_manager = DateBasedSyncManager()
    return sync_manager.get_databases_by_year_section(page_id, api_key, version)


def extract_database_id_from_url(url: str) -> Optional[str]:
    sync_manager = DateBasedSyncManager()
    return sync_manager._extract_database_id_from_url(url)


def extract_month_from_title(title: str) -> Optional[int]:
    sync_manager = DateBasedSyncManager()
    return sync_manager._extract_month_from_title(title)


def sync_databases_by_year_sections(main_page_id: str, api_key: str, version: str) -> int:
    """Sincroniza bases de datos usando la estructura de secciones por año"""
    sync_manager = DateBasedSyncManager()
    databases = sync_manager.get_databases_by_year_section(main_page_id, api_key, version)
    
    db = next(get_db())
    synced_count = 0
    
    try:
        for db_info in databases:
            existing = db.query(DatabaseMapping).filter(
                DatabaseMapping.database_id == db_info['id']
            ).first()
            
            if not existing:
                db_mapping = DatabaseMapping(
                    database_id=db_info['id'],
                    year=db_info['year'],
                    month=db_info['month'],
                    name=db_info['title']
                )
                db.add(db_mapping)
                synced_count += 1
            else:
                if existing.year != db_info['year']:
                    existing.year = db_info['year']
                    synced_count += 1
        
        db.commit()
    except Exception as e:
        db.rollback()
        raise e
    finally:
        db.close()
    
    return synced_count