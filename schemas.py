from pydantic import BaseModel
from typing import Optional


class DatabaseMappingBase(BaseModel):
    """Esquema base para mapeo de bases de datos"""
    database_id: str
    year: int
    month: int
    name: Optional[str] = None


class DatabaseMappingCreate(DatabaseMappingBase):
    """Esquema para creación de mapeo"""
    pass


class DatabaseMappingUpdate(BaseModel):
    """Esquema para actualización de mapeo"""
    database_id: Optional[str] = None
    year: Optional[int] = None
    month: Optional[int] = None
    name: Optional[str] = None


class DatabaseMapping(DatabaseMappingBase):
    """Esquema completo para mapeo de base de datos"""
    id: int
    
    class Config:
        from_attributes = True


class MonthYearRequest(BaseModel):
    """Esquema para solicitud de mes y año"""
    year: int
    month: int


class DatabaseInfo(BaseModel):
    """Esquema para información de base de datos"""
    database_id: str
    year: int
    month: int
    name: str


class AvailableMonth(BaseModel):
    """Esquema para mes disponible"""
    year: int
    month: int
    database_id: str
    name: str


class UploadRequest(BaseModel):
    """Esquema para solicitud de upload"""
    year: int
    month: int
    skip_duplicates: Optional[bool] = True