import pandas as pd
from datetime import datetime
from typing import List, Dict
import re


class ExcelAnalyzer:
    """Clase especializada en análisis y detección de estructura de archivos Excel"""
    
    def __init__(self):
        self.date_keywords = ['fecha', 'date', 'dia', 'time', 'cuando']
        self.money_keywords = {
            'cargo': ['cargo', 'debito', 'gasto', 'salida'],
            'abono': ['abono', 'credito', 'ingreso', 'entrada'],
            'monto': ['monto', 'valor', 'importe', 'cantidad', 'price', 'amount']
        }
        self.description_keywords = ['descripcion', 'description', 'concepto', 'detalle', 'note']
    
    def detect_date_columns(self, df: pd.DataFrame) -> List[str]:
        """Detecta columnas que podrían contener fechas"""
        date_columns = []
        
        for col in df.columns:
            col_lower = str(col).lower()
            if any(keyword in col_lower for keyword in self.date_keywords):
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
    
    def detect_money_columns(self, df: pd.DataFrame) -> Dict[str, List[str]]:
        """Detecta columnas de dinero"""
        money_columns = {
            'cargo': [],
            'abono': [],
            'monto': []
        }
        
        for col in df.columns:
            col_lower = str(col).lower()
            
            for category, keywords in self.money_keywords.items():
                if any(keyword in col_lower for keyword in keywords):
                    money_columns[category].append(col)
                    break
            else:
                if self._is_money_like_column(df[col]):
                    money_columns['monto'].append(col)
        
        return money_columns
    
    def detect_description_columns(self, df: pd.DataFrame) -> List[str]:
        """Detecta columnas de descripción"""
        desc_columns = []
        
        for col in df.columns:
            col_lower = str(col).lower()
            if any(keyword in col_lower for keyword in self.description_keywords):
                desc_columns.append(col)
        
        return desc_columns
    
    def _is_money_like_column(self, series: pd.Series) -> bool:
        """Verifica si una serie contiene valores que parecen dinero"""
        sample_values = series.dropna().head(10)
        if len(sample_values) == 0:
            return False
            
        money_like_count = 0
        for value in sample_values:
            if pd.isna(value):
                continue
            value_str = str(value)
            if ('$' in value_str or 
                any(char.isdigit() for char in value_str) and 
                any(char in value_str for char in ['$', '.', ','])):
                money_like_count += 1
        
        return len(sample_values) > 0 and (money_like_count / len(sample_values)) > 0.7
    
    def analyze_structure(self, df: pd.DataFrame) -> Dict:
        """Analiza la estructura completa del Excel"""
        date_columns = self.detect_date_columns(df)
        money_columns = self.detect_money_columns(df)
        description_columns = self.detect_description_columns(df)
        
        suggested_mapping = {}
        if date_columns:
            suggested_mapping['fecha'] = date_columns[0]
        if description_columns:
            suggested_mapping['descripcion'] = description_columns[0]
        if money_columns['cargo']:
            suggested_mapping['cargo'] = money_columns['cargo'][0]
        if money_columns['abono']:
            suggested_mapping['abono'] = money_columns['abono'][0]
        if money_columns['monto'] and not (money_columns['cargo'] or money_columns['abono']):
            suggested_mapping['monto'] = money_columns['monto'][0]
        
        return {
            "detected_columns": {
                "date_columns": date_columns,
                "money_columns": money_columns,
                "description_columns": description_columns
            },
            "suggested_mapping": suggested_mapping
        }
    
    def create_column_mapping(self, df: pd.DataFrame) -> Dict[str, str]:
        """Crea mapeo de columnas usando detección automática"""
        analysis = self.analyze_structure(df)
        return analysis["suggested_mapping"]
    
    def clean_dataframe_for_json(self, df: pd.DataFrame) -> pd.DataFrame:
        """Limpia el DataFrame para compatibilidad con JSON"""
        df_clean = df.copy()
        df_clean = df_clean.replace([float('inf'), float('-inf')], pd.NA)
        df_clean = df_clean.fillna(value=None)
        return df_clean