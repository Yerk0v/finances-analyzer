from typing import List, Optional
from database.models import DatabaseMapping, get_db
from schemas import DatabaseInfo, AvailableMonth


class DatabaseManager:
    """Clase especializada en gestión de bases de datos locales"""
    
    def __init__(self):
        pass
    
    def get_database_id_for_month(self, year: int, month: int) -> Optional[str]:
        """Obtiene el ID de base de datos para un año y mes específicos"""
        db = next(get_db())
        try:
            mapping = db.query(DatabaseMapping).filter(
                DatabaseMapping.year == year,
                DatabaseMapping.month == month
            ).first()
            
            if mapping:
                db_id_val = getattr(mapping, 'database_id')
                return db_id_val
            return None
        finally:
            db.close()
    
    def get_available_months(self) -> List[AvailableMonth]:
        """Obtiene los meses y años disponibles en la base de datos"""
        db = next(get_db())
        try:
            mappings = db.query(DatabaseMapping).all()
            
            available = []
            for mapping in mappings:
                year_val = getattr(mapping, 'year')
                month_val = getattr(mapping, 'month')
                db_id_val = getattr(mapping, 'database_id')
                name_val = getattr(mapping, 'name', None)
                
                available.append(AvailableMonth(
                    year=year_val,
                    month=month_val,
                    database_id=db_id_val,
                    name=name_val if name_val is not None else ""
                ))
            
            available.sort(key=lambda x: (x.year, x.month), reverse=True)
            
            return available
        finally:
            db.close()
    
    def clear_database(self):
        """Limpia todas las entradas de la base de datos"""
        db = next(get_db())
        try:
            db.query(DatabaseMapping).delete()
            db.commit()
        except Exception as e:
            db.rollback()
            raise e
        finally:
            db.close()
    
    def get_database_info(self, database_id: str) -> Optional[DatabaseInfo]:
        """Obtiene información de una base de datos específica"""
        db = next(get_db())
        try:
            mapping = db.query(DatabaseMapping).filter(
                DatabaseMapping.database_id == database_id
            ).first()
            
            if mapping:
                year_val = getattr(mapping, 'year')
                month_val = getattr(mapping, 'month')
                db_id_val = getattr(mapping, 'database_id')
                name_val = getattr(mapping, 'name', None)
                
                return DatabaseInfo(
                    database_id=db_id_val,
                    year=year_val,
                    month=month_val,
                    name=name_val if name_val is not None else ""
                )
            return None
        finally:
            db.close()
    
    def add_database_mapping(self, database_id: str, year: int, month: int, name: str) -> bool:
        """Añade un nuevo mapeo de base de datos"""
        db = next(get_db())
        try:
            existing = db.query(DatabaseMapping).filter(
                DatabaseMapping.database_id == database_id
            ).first()
            
            if existing:
                return False
            
            mapping = DatabaseMapping(
                database_id=database_id,
                year=year,
                month=month,
                name=name
            )
            db.add(mapping)
            db.commit()
            return True
        except Exception as e:
            db.rollback()
            raise e
        finally:
            db.close()