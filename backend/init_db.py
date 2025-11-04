import os
import sys
from dotenv import load_dotenv
import psycopg2
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from models import Base, User, AnalysisResult
from config import DATABASE_URL

# Load environment variables
load_dotenv()

# Database connection settings
DB_USER = os.getenv("DB_USER", "doadmin")
DB_PASSWORD = os.getenv("DB_PASSWORD")  # Set this in environment variables
DB_HOST = os.getenv("DB_HOST", "")
DB_PORT = os.getenv("DB_PORT", "25060")
DB_NAME = os.getenv("DB_NAME", "skin_analysis_ai")

def create_database():
    """Create the database if it doesn't exist."""
    # Connect to PostgreSQL server
    conn = psycopg2.connect(
        user=DB_USER,
        password=DB_PASSWORD,
        host=DB_HOST,
        port=DB_PORT,
        database="defaultdb"  # Connect to default database initially
    )
    conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
    cursor = conn.cursor()
    
    # Check if database exists
    cursor.execute("SELECT 1 FROM pg_catalog.pg_database WHERE datname = %s", (DB_NAME,))
    exists = cursor.fetchone()
    
    if not exists:
        print(f"Creating database {DB_NAME}...")
        try:
            cursor.execute(f'CREATE DATABASE {DB_NAME}')
            print(f"Database {DB_NAME} created successfully.")
        except Exception as e:
            print(f"Error creating database: {e}")
            conn.close()
            sys.exit(1)
    else:
        print(f"Database {DB_NAME} already exists.")
    
    cursor.close()
    conn.close()

def create_tables():
    """Create all tables defined in models.py"""
    engine = create_engine(DATABASE_URL)
    Base.metadata.create_all(bind=engine)
    print("✅ All tables created successfully!")

def migrate_doctor_review_columns():
    """Add doctor review columns to existing analysis_results table"""
    engine = create_engine(DATABASE_URL)
    
    # SQL statements to add new columns
    migration_sql = [
        "ALTER TABLE analysis_results ADD COLUMN IF NOT EXISTS doctor_reviewed_by INTEGER REFERENCES users(id);",
        "ALTER TABLE analysis_results ADD COLUMN IF NOT EXISTS doctor_reviewed_at TIMESTAMP WITH TIME ZONE;",
        "ALTER TABLE analysis_results ADD COLUMN IF NOT EXISTS doctor_comments TEXT;",
        "ALTER TABLE analysis_results ADD COLUMN IF NOT EXISTS doctor_tags JSON;",
        "ALTER TABLE analysis_results ADD COLUMN IF NOT EXISTS is_verified BOOLEAN DEFAULT FALSE;",
        "ALTER TABLE analysis_results ADD COLUMN IF NOT EXISTS verification_status VARCHAR(50);",
        "ALTER TABLE analysis_results ADD COLUMN IF NOT EXISTS priority_level VARCHAR(20) DEFAULT 'normal';",
        "ALTER TABLE analysis_results ADD COLUMN IF NOT EXISTS follow_up_required BOOLEAN DEFAULT FALSE;",
        "ALTER TABLE analysis_results ADD COLUMN IF NOT EXISTS follow_up_notes TEXT;"
    ]
    
    try:
        with engine.connect() as conn:
            for sql in migration_sql:
                conn.execute(text(sql))
            conn.commit()
        print("✅ Doctor review columns migration completed successfully!")
    except Exception as e:
        print(f"❌ Migration failed: {e}")
        raise

def migrate_doctor_permissions():
    """Add doctor permissions column to users table"""
    engine = create_engine(DATABASE_URL)
    
    try:
        # Use transaction for the entire migration
        with engine.begin() as conn:
            # Check if column already exists
            try:
                conn.execute(text("SELECT can_access_all_analyses FROM users LIMIT 1"))
                print("✅ Doctor permissions column already exists - skipping migration")
                return
            except Exception:
                # Column doesn't exist, proceed with migration
                pass
            
            print("➕ Adding can_access_all_analyses column to users table...")
            
            # Add the new column
            conn.execute(text("""
                ALTER TABLE users 
                ADD COLUMN can_access_all_analyses BOOLEAN DEFAULT FALSE
            """))
            
            # Update existing admins to have all access by default
            result = conn.execute(text("""
                UPDATE users 
                SET can_access_all_analyses = TRUE 
                WHERE role = 'admin'
            """))
            
            admin_count = result.rowcount
            print(f"✅ Doctor permissions migration completed! Updated {admin_count} admin users.")
            
    except Exception as e:
        print(f"❌ Doctor permissions migration failed: {e}")
        raise

def init_database():
    """Initialize the database with tables and run migrations"""
    print("🔄 Initializing database...")
    
    # Create tables
    create_tables()
    
    # Run migrations
    migrate_doctor_review_columns()
    migrate_doctor_permissions()
    
    print("✅ Database initialization complete!")

if __name__ == "__main__":
    create_database()
    init_database() 