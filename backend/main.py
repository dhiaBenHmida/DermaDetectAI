import os
# Removed load_dotenv, handled in config
# from dotenv import load_dotenv 
from fastapi import FastAPI, HTTPException, Body, File, UploadFile, Depends, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
import base64
import random
import json
import io
import time
import numpy as np
from PIL import Image
from typing import List, Dict, Optional, Union, Any
from sqlalchemy.orm import Session
# Config and DB imports - simplified
from config import API_TITLE, API_DESCRIPTION, API_VERSION, ALLOWED_ORIGINS, DATABASE_URL, MEDGEMMA_MODEL_DIR
from database import engine, SessionLocal, init_db, get_db, text
from models import Base, AnalysisResult, User
# Removed direct ML library imports if only used for loading
# import joblib 
# import tensorflow as tf 
# import mediapipe as mp 
# Schemas import - simplified
from schemas import (
    FaceMeshPoint, SkinCondition, HeatmapData, RecommendedProduct,
    SkinAnalysisRequest, SkinAnalysisResult, ApiResponse,
    AnalysisHistoryItem, UserLoginRequest, TokenResponse
)
# Import loaded models - simplified
# from ml_models import skin_classifier, face_mesh # Models loaded via functions now
# Import the loading functions - Corrected module name, kept HF loader
from ml_models import load_classifier_and_encoder, load_foundation_model_from_hf, initialize_face_mesh, predict_combined_conditions_full, is_foundation_model_loaded, get_foundation_model # Add other necessary functions if needed
# Import image processing and feature extraction functions - simplified
from image_processing import decode_base64_image, preprocess_image_for_facemesh, encode_image_to_base64
# Update imports from feature_extraction to the new functions - Added extract_features_with_facemesh
from feature_extraction import (
    get_foundation_model_embedding, # Renamed from generate_foundation_embedding
    # prepare_embedding_for_classifier, # This might be implicitly handled now or removed
    extract_features_with_facemesh
)
# Import mock data and functions - simplified
from mock_data import (
    SKIN_CONDITIONS, RECOMMENDED_PRODUCTS, SKIN_TYPES, SKIN_TONES,
    generate_realistic_face_mesh, generate_realistic_heatmap
)
# Import the core analysis function - simplified
from analysis_logic import perform_skin_analysis
# The API router which contains all endpoints - simplified
from api_routes import router as api_router
# Import MedGemma pipeline functions
from medgemma_pipeline import load_medgemma_model, is_medgemma_loaded, get_medgemma_pipe, shutdown_executor
import uvicorn
from datetime import datetime, timedelta
from jose import JWTError, jwt
import logging
from logging.config import dictConfig

# Removed ML Model loading code (moved to ml_models.py)
# CLASSIFIER_PATH = ...
# try:
#     skin_classifier = joblib.load(CLASSIFIER_PATH)
#     ...
# except ...:
#     ...
# mp_face_mesh = mp.solutions.face_mesh
# face_mesh = mp_face_mesh.FaceMesh(...)

# Removed config loading and DB URL definition (moved to config.py)
# load_dotenv()
# DB_USER = ...
# DB_PASSWORD = ...
# DB_HOST = ...
# DB_PORT = ...
# DB_NAME = ...
# DATABASE_URL = ...

# Removed DB engine, session, table creation (moved to database.py)
# engine = create_engine(DATABASE_URL)
# SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
# Base.metadata.create_all(bind=engine)

# Explicitly call table creation if needed (moved to database.py function)
# Consider calling this on app startup event
# create_tables()

# Removed get_db dependency function (moved to database.py)
# def get_db(): ...

# Constants for JWT authentication
SECRET_KEY = os.getenv("SECRET_KEY", "your-secret-key-for-development-only")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24  # 24 hours

# --- Centralized Logging Configuration ---
LOGGING_CONFIG = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "default": {
            "()": "uvicorn.logging.DefaultFormatter",
            "fmt": "%(levelprefix)s %(asctime)s - %(name)s - %(message)s",
            "use_colors": None,
        },
        "access": {
            "()": "uvicorn.logging.AccessFormatter",
            "fmt": '%(levelprefix)s %(asctime)s - %(client_addr)s - "%(request_line)s" %(status_code)s',
        },
    },
    "handlers": {
        "default": {
            "formatter": "default",
            "class": "logging.StreamHandler",
            "stream": "ext://sys.stderr",
        },
        "access": {
            "formatter": "access",
            "class": "logging.StreamHandler",
            "stream": "ext://sys.stdout",
        },
    },
    "loggers": {
        "uvicorn": {"handlers": ["default"], "level": "INFO", "propagate": False},
        "uvicorn.error": {"level": "INFO"},
        "uvicorn.access": {"handlers": ["access"], "level": "INFO", "propagate": False},
    },
    "root": {
        "level": "INFO",
        "handlers": ["default"],
    },
}

# Apply the logging configuration
dictConfig(LOGGING_CONFIG)

# Get the logger for the main module
logger = logging.getLogger(__name__)

# --- FastAPI App Initialization ---
def create_app() -> FastAPI:
    """Creates and configures the FastAPI application instance."""
    app = FastAPI(
        title=API_TITLE,
        description=API_DESCRIPTION,
        version=API_VERSION,
        root_path="/portfolioskinai_backend",
        # Add other FastAPI options here if needed (e.g., docs_url, redoc_url)
    )
    
    # --- DEPLOYMENT VERSION CHECK ---
    logging.info("--- PORTFOLIOSKINAI BACKEND v1.6 ---")
    
    # --- MODEL RELATIONSHIPS SETUP ---
    try:
        from models import setup_model_relationships
        setup_model_relationships()
    except Exception as e:
        logging.error(f"Failed to setup model relationships: {e}")
    
    # --- Middleware Setup ---
    app.add_middleware(
        CORSMiddleware,
        allow_origins=ALLOWED_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"], # Allow all standard methods
        allow_headers=["*"], # Allow all headers
    )

    # --- Event Handlers ---
    async def load_foundation_model_async():
        """Load foundation model asynchronously to avoid blocking startup."""
        try:
            print("DEBUG - Loading foundation model asynchronously...")
            import ml_models
            ml_models.foundation_model = load_foundation_model_from_hf()
            
            if ml_models.foundation_model is not None:
                print("DEBUG - Foundation model loaded: Success")
                # Warm up the model with a dummy inference to speed up first real request
                try:
                    print("DEBUG - Warming up foundation model...")
                    from image_processing import create_tf_example
                    import tensorflow as tf
                    # A valid, 1x1 transparent PNG's raw bytes. This is a proper image.
                    dummy_image = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNkYAAAAAYAAjCB0C8AAAAASUVORK5CYII=")
                    dummy_proto = create_tf_example(dummy_image)
                    if dummy_proto:
                        # Run a quick inference to warm up the model
                        ml_models.foundation_model(inputs=tf.constant([dummy_proto]))
                        print("DEBUG - Foundation model warmed up successfully")
                except Exception as warmup_e:
                    print(f"DEBUG - Model warmup failed (non-critical): {warmup_e}")
            else:
                print("DEBUG - Foundation model loaded: Failed")
        except Exception as e:
            print(f"DEBUG - Error loading foundation model: {e}")
            import ml_models
            ml_models.foundation_model = None

    @app.on_event("startup")
    async def startup_event():
        """Actions to perform on application startup."""
        print("Application startup sequence initiated...")
        
        # --- Database Connection & Migration ---
        try:
            print(f"Connecting to database: {DATABASE_URL}")
            db = SessionLocal()
            
            # 1. Test Connection
            db.execute(text("SELECT 1"))
            print("Database connection successful")
            
            # 2. Run a "poor man's migration" to add missing columns
            from sqlalchemy import inspect
            inspector = inspect(db.get_bind())
            
            # Check and migrate analysis_results table
            try:
                columns = [c['name'] for c in inspector.get_columns('analysis_results')]
                
                if 'medgemma_diagnosis' not in columns:
                    print("MIGRATING: Adding 'medgemma_diagnosis' column to 'analysis_results' table.")
                    db.execute(text('ALTER TABLE analysis_results ADD COLUMN medgemma_diagnosis JSON'))
                    db.commit()
                    print("MIGRATION: Column 'medgemma_diagnosis' added.")

                if 'medgemma_treatment' not in columns:
                    print("MIGRATING: Adding 'medgemma_treatment' column to 'analysis_results' table.")
                    db.execute(text('ALTER TABLE analysis_results ADD COLUMN medgemma_treatment JSON'))
                    db.commit()
                    print("MIGRATION: Column 'medgemma_treatment' added.")
            except Exception as e:
                print(f"INFO: analysis_results table migration check skipped: {e}")
            
            # Check and migrate users table for role-based system
            try:
                user_columns = [c['name'] for c in inspector.get_columns('users')]
                
                if 'role' not in user_columns:
                    print("MIGRATING: Adding 'role' column to 'users' table.")
                    db.execute(text("ALTER TABLE users ADD COLUMN role VARCHAR(50) DEFAULT 'user'"))
                    db.commit()
                    print("MIGRATION: Column 'role' added.")

                if 'is_active' not in user_columns:
                    print("MIGRATING: Adding 'is_active' column to 'users' table.")
                    db.execute(text("ALTER TABLE users ADD COLUMN is_active BOOLEAN DEFAULT true"))
                    db.commit()
                    print("MIGRATION: Column 'is_active' added.")

                if 'first_name' not in user_columns:
                    print("MIGRATING: Adding 'first_name' column to 'users' table.")
                    db.execute(text("ALTER TABLE users ADD COLUMN first_name VARCHAR(100)"))
                    db.commit()
                    print("MIGRATION: Column 'first_name' added.")

                if 'last_name' not in user_columns:
                    print("MIGRATING: Adding 'last_name' column to 'users' table.")
                    db.execute(text("ALTER TABLE users ADD COLUMN last_name VARCHAR(100)"))
                    db.commit()
                    print("MIGRATION: Column 'last_name' added.")

                if 'specialization' not in user_columns:
                    print("MIGRATING: Adding 'specialization' column to 'users' table.")
                    db.execute(text("ALTER TABLE users ADD COLUMN specialization VARCHAR(200)"))
                    db.commit()
                    print("MIGRATION: Column 'specialization' added.")

                if 'license_number' not in user_columns:
                    print("MIGRATING: Adding 'license_number' column to 'users' table.")
                    db.execute(text("ALTER TABLE users ADD COLUMN license_number VARCHAR(100)"))
                    db.commit()
                    print("MIGRATION: Column 'license_number' added.")

                if 'phone' not in user_columns:
                    print("MIGRATING: Adding 'phone' column to 'users' table.")
                    db.execute(text("ALTER TABLE users ADD COLUMN phone VARCHAR(20)"))
                    db.commit()
                    print("MIGRATION: Column 'phone' added.")

                if 'last_login' not in user_columns:
                    print("MIGRATING: Adding 'last_login' column to 'users' table.")
                    db.execute(text("ALTER TABLE users ADD COLUMN last_login TIMESTAMP"))
                    db.commit()
                    print("MIGRATION: Column 'last_login' added.")

                if 'updated_at' not in user_columns:
                    print("MIGRATING: Adding 'updated_at' column to 'users' table.")
                    db.execute(text("ALTER TABLE users ADD COLUMN updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP"))
                    db.commit()
                    print("MIGRATION: Column 'updated_at' added.")

                if 'password_hash' not in user_columns:
                    print("MIGRATING: Adding 'password_hash' column to 'users' table.")
                    db.execute(text("ALTER TABLE users ADD COLUMN password_hash VARCHAR(255)"))
                    db.commit()
                    print("MIGRATION: Column 'password_hash' added.")

                # Add address columns if they don't exist
                address_columns = ['address_line1', 'address_line2', 'city', 'state_province', 'postal_code', 'country']
                for col in address_columns:
                    if col not in user_columns:
                        default_value = "'Tunisia'" if col == 'country' else "NULL"
                        print(f"MIGRATING: Adding '{col}' column to 'users' table.")
                        db.execute(text(f"ALTER TABLE users ADD COLUMN {col} VARCHAR(255) DEFAULT {default_value}"))
                        db.commit()
                        print(f"MIGRATION: Column '{col}' added.")
                    
                print("User table migration check completed.")
            except Exception as e:
                print(f"INFO: users table migration check skipped: {e}")

            # 3. Initialize tables (creates them if they don't exist at all)
            init_db()
            print("Database tables check/creation completed.")
            # 4. Super admin and admin user creation removed for portfolio sanitization.

            # 6. Create patient management tables
            print("Creating patient management tables...")
            try:
                # Create patients table
                db.execute(text("""
                    CREATE TABLE IF NOT EXISTS patients (
                        id SERIAL PRIMARY KEY,
                        first_name VARCHAR(100) NOT NULL,
                        last_name VARCHAR(100) NOT NULL,
                        date_of_birth DATE,
                        gender VARCHAR(20),
                        phone_number VARCHAR(20),
                        email VARCHAR(255),
                        medical_record_number VARCHAR(50) UNIQUE,
                        primary_language VARCHAR(50) DEFAULT 'English',
                        emergency_contact_name VARCHAR(200),
                        emergency_contact_phone VARCHAR(20),
                        address_line1 VARCHAR(255),
                        address_line2 VARCHAR(255),
                        city VARCHAR(100),
                        state_province VARCHAR(100),
                        postal_code VARCHAR(20),
                        country VARCHAR(100),
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        is_active BOOLEAN DEFAULT true,
                        created_by_doctor_id INTEGER REFERENCES users(id)
                    )
                """))
                
                # Create doctor_patient_relationships table
                db.execute(text("""
                    CREATE TABLE IF NOT EXISTS doctor_patient_relationships (
                        id SERIAL PRIMARY KEY,
                        doctor_id INTEGER NOT NULL REFERENCES users(id),
                        patient_id INTEGER NOT NULL REFERENCES patients(id),
                        relationship_type VARCHAR(50) DEFAULT 'primary_care',
                        assigned_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        is_active BOOLEAN DEFAULT true,
                        notes TEXT
                    )
                """))
                
                # Create patient_medical_history table
                db.execute(text("""
                    CREATE TABLE IF NOT EXISTS patient_medical_history (
                        id SERIAL PRIMARY KEY,
                        patient_id INTEGER NOT NULL REFERENCES patients(id),
                        allergies TEXT,
                        current_medications TEXT,
                        medical_conditions TEXT,
                        surgical_history TEXT,
                        family_history TEXT,
                        skin_conditions_history TEXT,
                        previous_skin_treatments TEXT,
                        skin_allergies TEXT,
                        smoking_status VARCHAR(50),
                        alcohol_use VARCHAR(50),
                        occupation VARCHAR(200),
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        updated_by_doctor_id INTEGER NOT NULL REFERENCES users(id)
                    )
                """))
                
                # Add patient_id to analysis_results if not exists
                analysis_columns = [c['name'] for c in inspector.get_columns('analysis_results')]
                if 'patient_id' not in analysis_columns:
                    print("MIGRATING: Adding 'patient_id' column to 'analysis_results' table.")
                    db.execute(text('ALTER TABLE analysis_results ADD COLUMN patient_id INTEGER REFERENCES patients(id)'))
                    db.commit()
                    print("MIGRATION: Column 'patient_id' added.")
                
                # Create analysis_sessions table for session history tracking
                db.execute(text("""
                    CREATE TABLE IF NOT EXISTS analysis_sessions (
                        id SERIAL PRIMARY KEY,
                        analysis_id INTEGER NOT NULL REFERENCES analysis_results(id),
                        session_id VARCHAR(255) NOT NULL UNIQUE,
                        static_questions_answers JSON NOT NULL,
                        ai_questions_answers JSON,
                        session_timeline JSON NOT NULL,
                        total_questions_asked INTEGER DEFAULT 0,
                        session_duration_seconds INTEGER,
                        completion_status VARCHAR(50) DEFAULT 'in_progress',
                        started_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
                        completed_at TIMESTAMP WITH TIME ZONE,
                        created_by_doctor_id INTEGER REFERENCES users(id),
                        last_accessed_by INTEGER REFERENCES users(id),
                        access_count INTEGER DEFAULT 0
                    )
                """))
                
                # Create indexes for analysis_sessions
                db.execute(text("CREATE INDEX IF NOT EXISTS idx_analysis_sessions_analysis_id ON analysis_sessions(analysis_id)"))
                db.execute(text("CREATE INDEX IF NOT EXISTS idx_analysis_sessions_session_id ON analysis_sessions(session_id)"))
                
                db.commit()
                print("Patient management and analysis session tables created successfully")
                
            except Exception as e:
                print(f"INFO: Patient table creation skipped: {e}")
            
            db.close()
                
        except Exception as e:
            # This handles cases where the table doesn't exist yet, or other DB errors
            print(f"WARNING: Database pre-flight check failed: {e}")
            print("Will proceed, but database might be out of sync or uninitialized.")
            # Ensure tables are created if they didn't exist
            init_db()
            init_db()
            
        # --- Model Loading ---
        print("Loading essential ML models...")
        load_classifier_and_encoder()
        
        # Load MedGemma Model
        print("Loading MedGemma model...")
        load_medgemma_model(MEDGEMMA_MODEL_DIR)
        print("MedGemma model loading process initiated.")

        # Load foundation model asynchronously (non-blocking)
        print("Starting foundation model loading in background...")
        import asyncio
        import ml_models
        asyncio.create_task(load_foundation_model_async())
        print("Foundation model loading initiated in background.")
        
        print(f"{API_TITLE} v{API_VERSION} startup complete. Ready to serve requests.")

    @app.on_event("shutdown")
    async def shutdown_event():
        """Actions to perform on application shutdown."""
        print("Application shutdown sequence initiated...")
        # Clean up resources, like the thread pool executor for MedGemma
        shutdown_executor()
        print("Resources cleaned up. Application shutdown complete.")

    # --- Include API Routes ---
    # Add the router defined in api_routes.py
    # All routes defined in api_routes will be available under the /api prefix (defined in api_routes.py)
    app.include_router(api_router)

    # --- Root Endpoint (Optional) ---
    # Keep a simple root endpoint on the main app for basic reachability checks
    @app.get("/", tags=["Root"], summary="Root Endpoint Check")
    async def root():
        return {"message": f"Welcome to {API_TITLE}", "version": API_VERSION}
    
    # --- Health Check Endpoint (Required for Docker) ---
    @app.get("/health", tags=["Health"], summary="Docker Health Check")
    async def health_check_root():
        """Simple health check endpoint for Docker container health checks."""
        return {"status": "healthy", "timestamp": time.time()}

    # --- Authentication Functions ---
    # Import RBAC functions
    from rbac import get_current_user, get_current_active_user

    def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
        to_encode = data.copy()
        if expires_delta:
            expire = datetime.utcnow() + expires_delta
        else:
            expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
        to_encode.update({"exp": expire})
        encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
        return encoded_jwt

    # --- App Endpoints ---
    # NOTE: Major endpoints are now in api_routes.py and included via router.
    # The following endpoints can be considered legacy or for direct app use.

    # REMOVED: Duplicate health endpoints - using the ones in api_routes.py with logging
    # @app.get("/api/health", response_model=ApiResponse)
    # async def health_check():
    #     """Provides a detailed health check of the API."""
    #     return {"success": True, "data": {"status": "ok", "version": API_VERSION}}
    # 
    # @app.get("/health")
    # async def simple_health_check():
    #     """Provides a simple health check for load balancers."""
    #     return {"status": "ok"}

    # This is the main analysis endpoint, now better placed in the router.
    # If it's kept here, it should be for a specific reason.
    # For now, let's assume it is being migrated to api_router.
    # @app.post("/api/analyze", ...)

    # All history and result-fetching endpoints are in api_router.
    # @app.get("/api/analysis-history", ...)
    # @app.get("/api/analysis/{analysis_id}", ...)

    # Legacy or specific-use endpoints.
    # @app.post("/api/upload-image", ...)
    # @app.get("/api/conditions", ...)
    # @app.get("/api/products", ...)
    # @app.post("/api/debug-log", ...)


    # --- Authentication Endpoints ---

    # This is the new, correct authentication endpoint
    @app.post("/api/auth/token", response_model=TokenResponse, tags=["Authentication"])
    async def login_for_access_token(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
        """
        Authenticates a user and returns a JWT access token.
        - **username**: User's email address
        - **password**: User's password (for demo, any non-empty string)
        """
        logger.info(f"Login attempt for user: {form_data.username}")
        
        # Find user by email
        user = db.query(User).filter(User.email == form_data.username).first()
        
        if not user:
            logger.warning(f"User not found: {form_data.username}")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Incorrect username or password",
                headers={"WWW-Authenticate": "Bearer"},
            )
        
        # Check if user is active
        if not user.is_active:
            logger.warning(f"Inactive user login attempt: {form_data.username}")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User account is inactive",
                headers={"WWW-Authenticate": "Bearer"},
            )
        
        # Verify password
        from password_utils import verify_password, is_password_set
        
        if not form_data.password:
            logger.warning(f"Empty password for user: {form_data.username}")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Incorrect username or password",
                headers={"WWW-Authenticate": "Bearer"},
            )
        
        # Check if user has a password set
        if not is_password_set(user):
            logger.warning(f"No password set for user: {form_data.username}")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Account setup incomplete. Please contact administrator.",
                headers={"WWW-Authenticate": "Bearer"},
            )
        
        # Verify the password
        if not verify_password(form_data.password, user.password_hash):
            logger.warning(f"Invalid password for user: {form_data.username}")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Incorrect username or password",
                headers={"WWW-Authenticate": "Bearer"},
            )
        
        # Update last login
        user.last_login = datetime.utcnow()
        db.commit()
        
        # Create and return the access token
        access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
        access_token = create_access_token(
            data={"sub": str(user.id)}, expires_delta=access_token_expires
        )
        
        logger.info(f"User '{form_data.username}' authenticated successfully. User ID: {user.id}, Role: {user.role}")
        
        return {
            "access_token": access_token,
            "token_type": "bearer",
            "user_id": str(user.id),
            "role": user.role
        }


    # This is a sample protected endpoint
    @app.get("/api/users/me", tags=["Authentication"])
    async def read_users_me(current_user: User = Depends(get_current_user)):
        from rbac import get_user_full_name
        return {
            "user_id": current_user.id,
            "email": current_user.email,
            "role": current_user.role,
            "full_name": get_user_full_name(current_user),
            "first_name": current_user.first_name,
            "last_name": current_user.last_name,
            "specialization": current_user.specialization,
            "is_active": current_user.is_active,
            "last_login": current_user.last_login.isoformat() if current_user.last_login else None
        }

    # === PATIENT MANAGEMENT ENDPOINTS ===
    
    @app.post("/api/patients/select", tags=["Patient Management"])
    async def select_or_create_patient_endpoint(
        request: dict,
        db: Session = Depends(get_db),
        current_user: User = Depends(get_current_user)
    ):
        """Select existing patient or create new one before analysis."""
        from patient_schemas import PatientSelectionRequest
        from patient_routes import select_or_create_patient
        # Convert dict to Pydantic model
        validated_request = PatientSelectionRequest(**request)
        return await select_or_create_patient(validated_request, db, current_user)
    
    @app.get("/api/patients/list", tags=["Patient Management"])
    async def get_doctor_patients_endpoint(
        page: int = 1,
        per_page: int = 20,
        search: str = None,
        current_user: User = Depends(get_current_user),
        db: Session = Depends(get_db)
    ):
        """Get paginated list of patients for the current doctor."""
        from patient_routes import get_doctor_patients
        return await get_doctor_patients(page, per_page, search, current_user, db)
    
    @app.get("/api/patients/{patient_id}", tags=["Patient Management"])
    async def get_patient_details_endpoint(
        patient_id: int,
        current_user: User = Depends(get_current_user),
        db: Session = Depends(get_db)
    ):
        """Get detailed patient information."""
        from patient_routes import get_patient_details
        return await get_patient_details(patient_id, current_user, db)
    
    @app.get("/api/patients/dashboard/stats", tags=["Patient Management"])
    async def get_dashboard_patient_stats_endpoint(
        current_user: User = Depends(get_current_user),
        db: Session = Depends(get_db)
    ):
        """Get patient statistics for doctor dashboard."""
        from patient_routes import get_dashboard_patient_stats
        return await get_dashboard_patient_stats(current_user, db)

    # --- Main Execution Guard ---
    if __name__ == "__main__":
        # This block allows running the app directly for development
        print("Starting server with Uvicorn...")
        uvicorn.run(
            "main:create_app", 
            host="0.0.0.0", 
            port=8000, 
            reload=True,
            factory=True
        )

    return app

# Create the app instance by calling the factory function
app = create_app()