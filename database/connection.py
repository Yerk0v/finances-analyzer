from sqlalchemy import create_engine, Column, String, Integer
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from sqlalchemy import create_engine, Column, String, Integer
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from pydantic import BaseModel
from typing import Optional

DATABASE_URL = "sqlite:///./database/finances.db"

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class DatabaseMapping(Base):
    __tablename__ = "database_mappings"
    
    id = Column(Integer, primary_key=True, index=True)
    database_id = Column(String, unique=True, index=True)
    year = Column(Integer)
    month = Column(Integer)
    name = Column(String)

Base.metadata.create_all(bind=engine)

class DatabaseMappingSchema(BaseModel):
    database_id: str
    year: int
    month: int
    name: str
    
class MonthYearRequest(BaseModel):
    year: int
    month: int

class UploadRequest(BaseModel):
    year: int
    month: int
    skip_duplicates: Optional[bool] = True

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()