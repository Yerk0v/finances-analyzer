import requests
from typing import Dict
from utils.currency import CurrencyFormatter
from utils.date import DateValidator


class NotionPropertiesBuilder:
    """Clase especializada en construcción de propiedades para Notion"""
    
    def __init__(self):
        self.currency_formatter = CurrencyFormatter()
        self.date_validator = DateValidator()
    
    def get_database_properties(self, database_id: str, api_key: str, version: str) -> Dict[str, str]:
        """Obtiene las propiedades de una base de datos de Notion"""
        url = f"https://api.notion.com/v1/databases/{database_id}"
        
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Notion-Version": version
        }
        
        response = requests.get(url, headers=headers)
        
        if response.status_code != 200:
            return {}
        
        db_data = response.json()
        properties = db_data.get('properties', {})
        
        prop_mapping = {}
        
        for prop_name, prop_data in properties.items():
            prop_type = prop_data.get('type', '')
            
            if prop_type == 'title':
                prop_mapping['title'] = prop_name
            elif prop_type == 'number':
                prop_mapping['number'] = prop_name  
            elif prop_type == 'date':
                prop_mapping['date'] = prop_name
            elif prop_type == 'rich_text':
                prop_mapping['rich_text'] = prop_name
        
        return prop_mapping
    
    def build_properties(self, row, column_mapping: Dict[str, str], database_id: str, api_key: str, version: str) -> dict:
        """Construye las propiedades dinámicamente para Notion"""
        prop_mapping = self.get_database_properties(database_id, api_key, version)
        
        if not prop_mapping:
            raise Exception("No se pudieron obtener las propiedades de la base de datos")
        
        properties = {}
        
        # Descripción/Título
        desc_col = column_mapping.get('descripcion', 'Descripcion')
        descripcion = str(row.get(desc_col, 'Sin descripción')).strip()
        
        if 'title' in prop_mapping:
            properties[prop_mapping['title']] = {
                "title": [{"text": {"content": descripcion}}]
            }
        
        # Monto
        cargo_col = column_mapping.get('cargo', 'Cargo')
        abono_col = column_mapping.get('abono', 'Abono')
        monto_col = column_mapping.get('monto')
        
        if monto_col and monto_col in row.index:
            monto = self.currency_formatter.clean_currency_value(row.get(monto_col, 0))
        else:
            cargo = self.currency_formatter.clean_currency_value(row.get(cargo_col, 0))
            abono = self.currency_formatter.clean_currency_value(row.get(abono_col, 0))
            monto = self.currency_formatter.calculate_amount_from_charges(cargo, abono)
        
        if 'number' in prop_mapping:
            properties[prop_mapping['number']] = {
                "number": monto
            }
        
        # Notas
        if 'rich_text' in prop_mapping:
            properties[prop_mapping['rich_text']] = {
                "rich_text": [{"text": {"content": "-"}}]
            }
        
        # Fecha
        fecha_col = column_mapping.get('fecha', 'Fecha')
        fecha_iso = self.date_validator.parse_date(row.get(fecha_col))
        
        if 'date' in prop_mapping:
            properties[prop_mapping['date']] = {
                "date": {"start": fecha_iso}
            }
        
        return properties


def format_clp_currency(amount: float) -> str:
    """Función de compatibilidad - usar CurrencyFormatter en su lugar"""
    formatter = CurrencyFormatter()
    return formatter.format_clp_currency(amount)


def get_database_properties(database_id: str, api_key: str, version: str) -> Dict[str, str]:
    """Función de compatibilidad - usar NotionPropertiesBuilder en su lugar"""
    builder = NotionPropertiesBuilder()
    return builder.get_database_properties(database_id, api_key, version)


def convert_to_notion_properties_dynamic(row, column_mapping: Dict[str, str], database_id: str, api_key: str, version: str) -> dict:
    """Función de compatibilidad - usar NotionPropertiesBuilder en su lugar"""
    builder = NotionPropertiesBuilder()
    return builder.build_properties(row, column_mapping, database_id, api_key, version)