from sqlalchemy import Column, Integer, String, create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
import os
from dotenv import load_dotenv

load_dotenv()

Base = declarative_base()

class DatabaseMapping(Base):
    """Modelo ORM para mapeo de bases de datos Notion"""
    __tablename__ = "database_mappings"
    
    id = Column(Integer, primary_key=True, index=True)
    database_id = Column(String, unique=True, index=True, nullable=False)
    year = Column(Integer, nullable=False)
    month = Column(Integer, nullable=False)
    name = Column(String, nullable=True)
    
    def __repr__(self):
        return f"<DatabaseMapping(id={self.id}, db_id={self.database_id}, year={self.year}, month={self.month})>"


# Configuración para PostgreSQL/Supabase
DATABASE_URL = os.getenv(
    "DATABASE_URL", 
    "postgresql://postgres:postgres@localhost:5432/finances"
)

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base.metadata.create_all(bind=engine)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()