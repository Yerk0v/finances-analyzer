import pandas as pd
from typing import Union


class CurrencyFormatter:
    """Clase especializada en formateo y conversión de valores monetarios"""
    
    def __init__(self, currency_symbol: str = "CLP"):
        self.currency_symbol = currency_symbol
    
    def clean_currency_value(self, value: Union[str, float, int]) -> float:
        """Limpia y convierte un valor monetario a float"""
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
    
    def format_clp_currency(self, amount: float) -> str:
        """Formatea un monto en formato CLP"""
        if amount == 0:
            return f"{self.currency_symbol} 0"
        
        abs_amount = abs(amount)
        formatted_number = f"{abs_amount:,.0f}".replace(',', '.')
        
        if amount < 0:
            return f"-{self.currency_symbol} {formatted_number}"
        else:
            return f"{self.currency_symbol} {formatted_number}"
    
    def calculate_amount_from_charges(self, cargo: float, abono: float) -> float:
        """Calcula el monto final basado en cargos y abonos"""
        if cargo > 0:
            return -cargo
        elif abono > 0:
            return abono
        else:
            return 0