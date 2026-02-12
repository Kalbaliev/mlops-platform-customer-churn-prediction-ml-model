import os
import yaml
from pathlib import Path
from sqlmodel import create_engine, SQLModel, Session, text

# Load config
config_path = Path(__file__).parent.parent / "config" / "config.yaml"
with open(config_path) as f:
    config = yaml.safe_load(f)

# Get database credentials from config
db_config = config['database']
host = db_config['host']
port = db_config['port']
database = db_config['database']
user = db_config['user']
password = db_config['password']

DATABASE_URL = f"postgresql://{user}:{password}@{host}:{port}/{database}"
engine = create_engine(DATABASE_URL, echo=False)

def create_db_and_tables():
    """Initialize database: create schema and tables"""
    from models import ApiUser, ChurnPrediction  # Import models to register tables
    
    schema_name = 'mlops_serving'
    
    with engine.connect() as conn:
        conn.execute(text(f'CREATE SCHEMA IF NOT EXISTS "{schema_name}"'))
        conn.commit()
    
    SQLModel.metadata.create_all(engine)

def get_db():
    """Database session dependency for FastAPI"""
    db = Session(engine)
    try:
        yield db
    finally:
        db.close()
