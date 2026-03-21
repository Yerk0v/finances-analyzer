import requests
import re
from typing import Dict, List, Optional
from .models import DatabaseMapping, get_db
from datetime import datetime

def get_child_databases(page_id: str, api_key: str, version: str) -> List[Dict]:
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
    
    for block in data.get('results', []):
        if block.get('type') == 'child_database':
            title = block.get('child_database', {}).get('title', '')
            databases.append({
                'id': block['id'],
                'title': title
            })
        elif block.get('type') == 'paragraph':
            rich_text = block.get('paragraph', {}).get('rich_text', [])
            for text in rich_text:
                if text.get('type') == 'text' and text.get('text', {}).get('link'):
                    link_url = text['text']['link']['url']
                    if 'notion.so' in link_url:
                        db_id = extract_database_id_from_url(link_url)
                        if db_id:
                            databases.append({
                                'id': db_id,
                                'title': text['text']['content']
                            })
    
    return databases

def extract_database_id_from_url(url: str) -> Optional[str]:
    pattern = r'([a-f0-9]{32})'
    match = re.search(pattern, url)
    return match.group(1) if match else None

def parse_month_year_from_title(title: str) -> tuple:
    months = {
        'january': 1, 'february': 2, 'march': 3, 'april': 4, 'may': 5, 'june': 6,
        'july': 7, 'august': 8, 'september': 9, 'october': 10, 'november': 11, 'december': 12,
        'enero': 1, 'febrero': 2, 'marzo': 3, 'abril': 4, 'mayo': 5, 'junio': 6,
        'julio': 7, 'agosto': 8, 'septiembre': 9, 'octubre': 10, 'noviembre': 11, 'diciembre': 12
    }
    
    title_lower = title.lower()
    
    year = None
    month = None
    
    year_match = re.search(r'20\d{2}', title)
    if year_match:
        year = int(year_match.group())
    
    if not year:
        current_year = datetime.now().year
        current_month = datetime.now().month
        year = current_year
    
    for month_name, month_num in months.items():
        if month_name in title_lower:
            month = month_num
            break
    
    return (year, month) if year and month else (None, None)

def sync_databases(main_page_id: str, api_key: str, version: str) -> int:
    databases = get_child_databases(main_page_id, api_key, version)
    
    db = next(get_db())
    synced_count = 0
    
    try:
        for db_info in databases:
            year, month = parse_month_year_from_title(db_info['title'])
            
            if year and month:
                existing = db.query(DatabaseMapping).filter(
                    DatabaseMapping.database_id == db_info['id']
                ).first()
                
                if not existing:
                    db_mapping = DatabaseMapping(
                        database_id=db_info['id'],
                        year=year,
                        month=month,
                        name=db_info['title']
                    )
                    db.add(db_mapping)
                    synced_count += 1
        
        db.commit()
    except Exception as e:
        db.rollback()
        raise e
    finally:
        db.close()
    
    return synced_count

def get_database_id_for_month(year: int, month: int) -> Optional[str]:
    db = next(get_db())
    
    try:
        mapping = db.query(DatabaseMapping).filter(
            DatabaseMapping.year == year,
            DatabaseMapping.month == month
        ).first()
        
        if mapping:
            return getattr(mapping, 'database_id')
        
        mappings = db.query(DatabaseMapping).filter(
            DatabaseMapping.month == month
        ).order_by(DatabaseMapping.year.desc()).all()
        
        if mappings:
            first_mapping = mappings[0]
            year_val = getattr(first_mapping, 'year')
            month_val = getattr(first_mapping, 'month')
            db_id = getattr(first_mapping, 'database_id')
            print(f"Warning: No se encontró {month}/{year}, usando {month_val}/{year_val}")
            return db_id
        
        return None
    finally:
        db.close()

def validate_excel_dates_match_month(df, column_mapping: dict, year: int, month: int) -> bool:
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
                
                formats = ["%d-%m-%Y", "%d/%m/%Y", "%Y-%m-%d"]
                parsed_date = None
                
                for fmt in formats:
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