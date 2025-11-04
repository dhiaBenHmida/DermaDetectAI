from sqlalchemy import create_engine, Column, Integer, String, Boolean, Float, DateTime, Text, JSON, text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from datetime import datetime
import os
from typing import Generator
import logging

# Import the database connection string from config instead of using SQLite - Simplified
from config import DATABASE_URL

# Setup logging
logger = logging.getLogger(__name__)

# Create SQLAlchemy engine with the PostgreSQL connection
print(f"Initializing database connection to: {DATABASE_URL}")
engine = create_engine(DATABASE_URL)

# Create a SessionLocal class
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Create a Base class
Base = declarative_base()

# Note: We've removed the SkinAnalysis model from here as we should use
# the AnalysisResult model from models.py instead to avoid duplication.
# This ensures both endpoints use the same table schema.

# Initialize the database
def init_db():
    # Import models here to avoid circular imports - Simplified
    from models import Base as ModelsBase
    
    print("Creating database tables if they don't exist...")
    try:
        ModelsBase.metadata.create_all(bind=engine)
        print("Database tables created/verified successfully")
    except Exception as e:
        print(f"Error creating database tables: {str(e)}")
        raise

# Dependency to get the database session
def get_db_session() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        # Test the connection with proper SQLAlchemy syntax
        db.execute(text("SELECT 1"))
        yield db
    finally:
        db.close()

# For backward compatibility
get_db = get_db_session
