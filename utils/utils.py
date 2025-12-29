import pandas as pd
from datetime import datetime
from typing import List, Dict, Optional
import requests
import re

def clean_currency_value(value) -> float:
    if pd.isna(value) or value == '' or value == 0:
        return 0
    
    value_str = str(value).strip()
    value_str = value_str.replace('$', '').replace(' ', '')
    
    if '.' in value_str and ',' in value_str:
        if value_str.rfind('.') > value_str.rfind(','):
            value_str = value_str.replace(',', '')
        else:
            value_str = value_str.replace('.', '').replace(',', '.')
    elif '.' in value_str and len(value_str.split('.')[-1]) == 3:
        value_str = value_str.replace('.', '')
    elif ',' in value_str:
        value_str = value_str.replace(',', '.')
    
    try:
        return float(value_str)
    except ValueError:
        return 0


def parse_date(date_value) -> str:
    if pd.isna(date_value):
        return datetime.now().strftime("%Y-%m-%d")
    
    if isinstance(date_value, datetime):
        return date_value.strftime("%Y-%m-%d")
    
    date_str = str(date_value).strip()
    
    formats = [
        "%d-%m-%Y",
        "%d/%m/%Y",
        "%Y-%m-%d",
    ]
    
    for fmt in formats:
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


def get_existing_transactions(api_key: str, database_id: str, version: str) -> List[Dict]:
    url = f"https://api.notion.com/v1/databases/{database_id}/query"
    
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "Notion-Version": version
    }
    
    all_transactions = []
    has_more = True
    start_cursor = None
    
    while has_more:
        payload = {}
        if start_cursor:
            payload["start_cursor"] = start_cursor
        
        response = requests.post(url, headers=headers, json=payload)
        
        if response.status_code != 200:
            return []
        
        data = response.json()
        results = data.get('results', [])
        
        for page in results:
            props = page.get('properties', {})
            
            expense_name = props.get('Expense name', {})
            title_list = expense_name.get('title', [])
            descripcion = title_list[0].get('plain_text', '') if title_list else ''
            
            money = props.get('Money', {}).get('number', 0)
            
            date_prop = props.get('Date of Expense', {})
            date_obj = date_prop.get('date', {})
            fecha = date_obj.get('start', '') if date_obj else ''
            
            all_transactions.append({
                'fecha': fecha,
                'descripcion': descripcion,
                'monto': money
            })
        
        has_more = data.get('has_more', False)
        start_cursor = data.get('next_cursor')
    
    return all_transactions


def clean_dataframe_for_json(df: pd.DataFrame) -> pd.DataFrame:
    """Función de compatibilidad - usar ExcelAnalyzer.clean_dataframe_for_json en su lugar"""
    df_clean = df.copy()
    # Reemplazar infinitos con NaN primero
    df_clean = df_clean.replace([float('inf'), float('-inf')], pd.NA)
    # Convertir todos los NaN/NA a None para compatibilidad con JSON
    df_clean = df_clean.fillna(value=None)
    return df_clean


def detect_date_columns(df: pd.DataFrame) -> List[str]:
    date_columns = []
    
    for col in df.columns:
        col_lower = str(col).lower()
        if any(keyword in col_lower for keyword in ['fecha', 'date', 'dia', 'time', 'cuando']):
            date_columns.append(col)
            continue
            
        sample_values = df[col].dropna().head(10)
        if len(sample_values) == 0:
            continue
            
        date_like_count = 0
        
        for value in sample_values:
            if pd.isna(value):
                continue
            if isinstance(value, datetime):
                date_like_count += 1
            elif isinstance(value, str):
                date_patterns = [
                    r'\d{1,2}[-/]\d{1,2}[-/]\d{2,4}',
                    r'\d{4}[-/]\d{1,2}[-/]\d{1,2}'
                ]
                if any(re.search(pattern, str(value)) for pattern in date_patterns):
                    date_like_count += 1
        
        if len(sample_values) > 0 and (date_like_count / len(sample_values)) > 0.7:
            date_columns.append(col)
    
    return date_columns


def detect_money_columns(df: pd.DataFrame) -> Dict[str, List[str]]:
    money_columns = {
        'cargo': [],
        'abono': [],
        'monto': []
    }
    
    for col in df.columns:
        col_lower = str(col).lower()
        
        if any(keyword in col_lower for keyword in ['cargo', 'debito', 'gasto', 'salida']):
            money_columns['cargo'].append(col)
        elif any(keyword in col_lower for keyword in ['abono', 'credito', 'ingreso', 'entrada']):
            money_columns['abono'].append(col)
        elif any(keyword in col_lower for keyword in ['monto', 'valor', 'importe', 'cantidad', 'price', 'amount']):
            money_columns['monto'].append(col)
        else:
            sample_values = df[col].dropna().head(10)
            if len(sample_values) == 0:
                continue
                
            money_like_count = 0
            for value in sample_values:
                if pd.isna(value):
                    continue
                value_str = str(value)
                if ('$' in value_str or 
                    any(char.isdigit() for char in value_str) and 
                    any(char in value_str for char in ['$', '.', ','])):
                    money_like_count += 1
            
            if len(sample_values) > 0 and (money_like_count / len(sample_values)) > 0.7:
                if any(keyword in col_lower for keyword in ['cargo', 'gasto', 'debito', 'out', 'egreso']):
                    money_columns['cargo'].append(col)
                elif any(keyword in col_lower for keyword in ['abono', 'ingreso', 'credito', 'in', 'entrada']):
                    money_columns['abono'].append(col)
                else:
                    money_columns['monto'].append(col)
    
    return money_columns


def detect_description_columns(df: pd.DataFrame) -> List[str]:
    desc_columns = []
    
    for col in df.columns:
        col_lower = str(col).lower()
        if any(keyword in col_lower for keyword in ['descripcion', 'description', 'concepto', 'detalle', 'note']):
            desc_columns.append(col)
    
    return desc_columns


def convert_to_notion_properties(row: pd.Series, column_mapping: Optional[Dict[str, str]] = None) -> dict:
    if column_mapping is None:
        column_mapping = {
            'fecha': 'Fecha',
            'descripcion': 'Descripcion',
            'cargo': 'Cargo',
            'abono': 'Abono'
        }
    
    properties = {}
    
    desc_col = column_mapping.get('descripcion', 'Descripcion')
    descripcion = str(row.get(desc_col, 'Sin descripción')).strip()
    properties['Expense name'] = {
        "title": [{"text": {"content": descripcion}}]
    }
    
    cargo_col = column_mapping.get('cargo', 'Cargo')
    abono_col = column_mapping.get('abono', 'Abono')
    monto_col = column_mapping.get('monto')
    
    if monto_col and monto_col in row.index:
        monto = clean_currency_value(row.get(monto_col, 0))
    else:
        cargo = clean_currency_value(row.get(cargo_col, 0))
        abono = clean_currency_value(row.get(abono_col, 0))
        
        if cargo > 0:
            monto = -cargo
        elif abono > 0:
            monto = abono
        else:
            monto = 0
    
    properties['Money'] = {
        "number": monto
    }
    
    properties['Notes'] = {
        "rich_text": [{"text": {"content": "-"}}]
    }
    
    fecha_col = column_mapping.get('fecha', 'Fecha')
    fecha_iso = parse_date(row.get(fecha_col))
    properties['Date of Expense'] = {
        "date": {"start": fecha_iso}
    }
    
    return properties


def is_duplicate(fecha: str, descripcion: str, monto: float, existing_transactions: List[Dict]) -> bool:
    for transaction in existing_transactions:
        if (transaction['fecha'] == fecha and 
            transaction['descripcion'] == descripcion and 
            abs(transaction['monto'] - monto) < 0.01):
            return True
    return False