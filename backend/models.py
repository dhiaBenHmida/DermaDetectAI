from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, ForeignKey, JSON, Text
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import datetime
from database import Base

class AnalysisResult(Base):
    __tablename__ = "analysis_results"
    
    id = Column(Integer, primary_key=True, index=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Analysis metadata
    user_id = Column(Integer, ForeignKey("users.id"), index=True, nullable=True)  # Foreign key to users table
    patient_id = Column(Integer, ForeignKey("patients.id"), index=True, nullable=True)  # Foreign key to patients table
    
    # Relationships (Patient will be available after patient_models import)
    # patient = relationship("Patient", back_populates="analyses")
    analysis_time = Column(Float)  # Processing time in seconds
    face_detected = Column(Boolean, default=True)
    
    # User information
    age = Column(Integer, nullable=True)
    gender = Column(String, nullable=True)
    skin_concerns = Column(JSON, nullable=True)
    
    # Device and context metadata
    device_info = Column(JSON, nullable=True)
    screen_size = Column(JSON, nullable=True)
    browser_info = Column(String, nullable=True)
    location = Column(JSON, nullable=True)
    lighting_condition = Column(String, nullable=True)
    focus_areas = Column(JSON, nullable=True)
    
    # Analysis results
    summary = Column(Text)
    skin_type = Column(String, nullable=True)
    skin_tone = Column(String, nullable=True)
    
    # Store JSON data for complex structures
    conditions = Column(JSON)  # Detected skin conditions
    face_mesh_points = Column(JSON, nullable=True)  # Face mesh coordinates
    heatmap_data = Column(JSON, nullable=True)  # Heatmap data
    medgemma_diagnosis = Column(JSON, nullable=True) # Stored MedGemma diagnosis
    medgemma_treatment = Column(JSON, nullable=True) # Stored MedGemma treatment plan
    
    # The original image is stored as base64 for reference
    # For a production app, consider saving images to object storage instead
    original_image = Column(Text)
    processed_image = Column(Text, nullable=True)
    
    # Recommended products
    recommended_products = Column(JSON)

# Analysis Session History Model
class AnalysisSession(Base):
    __tablename__ = "analysis_sessions"
    
    id = Column(Integer, primary_key=True, index=True)
    analysis_id = Column(Integer, ForeignKey("analysis_results.id"), nullable=False, index=True)
    session_id = Column(String(255), nullable=False, unique=True, index=True)
    
    # Session Flow Data
    static_questions_answers = Column(JSON, nullable=False)  # 17 pre-photo questions
    ai_questions_answers = Column(JSON, nullable=True)       # Dynamic AI questions
    session_timeline = Column(JSON, nullable=False)         # Step-by-step progression
    
    # Session Metadata
    total_questions_asked = Column(Integer, default=0)
    session_duration_seconds = Column(Integer, nullable=True)
    completion_status = Column(String(50), default='in_progress')  # in_progress, completed, abandoned
    
    # Timestamps
    started_at = Column(DateTime(timezone=True), server_default=func.now())
    completed_at = Column(DateTime(timezone=True), nullable=True)
    
    # Doctor Access Tracking
    created_by_doctor_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    last_accessed_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    access_count = Column(Integer, default=0)
    
    # Relationships
    analysis_result = relationship("AnalysisResult", back_populates="session_history")
    created_by_doctor = relationship("User", foreign_keys=[created_by_doctor_id])
    last_accessed_by_user = relationship("User", foreign_keys=[last_accessed_by])
    
# DoctorCaseReview Model
class DoctorCaseReview(Base):
    __tablename__ = "doctor_case_reviews"
    
    id = Column(Integer, primary_key=True, index=True)
    analysis_id = Column(Integer, ForeignKey("analysis_results.id"), index=True)
    doctor_id = Column(Integer, ForeignKey("users.id"), index=True)
    
    comment = Column(Text, nullable=True)
    reviewed_at = Column(DateTime(timezone=True), server_default=func.now())
    tags = Column(JSON, nullable=True)  # e.g., ["accurate", "needs_followup", "incorrect"]
    verification_status = Column(String, nullable=True)  # "correct", "incorrect", "needs_review", "followup_required"
    priority_level = Column(String, default="normal")  # "low", "normal", "high", "urgent"
    follow_up_required = Column(Boolean, default=False)
    follow_up_notes = Column(Text, nullable=True)

    # Relationships
    analysis_result = relationship("AnalysisResult", back_populates="doctor_reviews")
    doctor = relationship("User", back_populates="case_reviews_made")

class User(Base):
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Authentication and role fields
    role = Column(String, default="user", index=True)  # "super_admin", "admin", "doctor", "user"
    is_active = Column(Boolean, default=True)
    password_hash = Column(String, nullable=True)  # Hashed password
    
    # Permission fields
    can_access_all_analyses = Column(Boolean, default=False)  # Allows doctors to see all patient analyses (admin-granted permission)
    
    # Doctor-specific fields
    first_name = Column(String, nullable=True)
    last_name = Column(String, nullable=True)
    specialization = Column(String, nullable=True)  # e.g., "Dermatology", "General Practice"
    license_number = Column(String, nullable=True, unique=True)
    phone = Column(String, nullable=True)
    
    # Address information
    address_line1 = Column(String, nullable=True)  # Street address
    address_line2 = Column(String, nullable=True)  # Apartment, suite, etc.
    city = Column(String, nullable=True)
    state_province = Column(String, nullable=True)
    postal_code = Column(String, nullable=True)
    country = Column(String, nullable=True)
    
    # Additional metadata
    last_login = Column(DateTime(timezone=True), nullable=True)
    
    # Relationships
    analysis_history = relationship("AnalysisResult", back_populates="user", foreign_keys=[AnalysisResult.user_id])
    
    # Relationships will be set up after all models are imported
    pass

# === RELATIONSHIPS SETUP ===
# These are set up after all models are defined to avoid circular import issues

def setup_model_relationships():
    """Set up all model relationships after imports are complete"""
    # Import patient models here to avoid circular imports
    try:
        from patient_models import Patient, DoctorPatientRelationship
        
        # Set up User relationships with Patient models
        User.created_patients = relationship("Patient", back_populates="created_by_doctor", 
                                           foreign_keys="Patient.created_by_doctor_id")
        User.patient_relationships = relationship("DoctorPatientRelationship", back_populates="doctor")
        
        # Set up AnalysisResult relationships
        AnalysisResult.user = relationship("User", back_populates="analysis_history", 
                                         foreign_keys=[AnalysisResult.user_id])
        AnalysisResult.patient = relationship("Patient", back_populates="analysis_results", 
                                            foreign_keys=[AnalysisResult.patient_id])
        AnalysisResult.doctor_reviews = relationship("DoctorCaseReview", back_populates="analysis_result", 
                                                    cascade="all, delete-orphan")
        AnalysisResult.session_history = relationship("AnalysisSession", back_populates="analysis_result",
                                                     cascade="all, delete-orphan")
        
        # Set up User case review relationships  
        User.case_reviews_made = relationship("DoctorCaseReview", back_populates="doctor")
        
        print("✅ Model relationships configured successfully")
        
    except ImportError as e:
        print(f"⚠️ Could not set up patient relationships: {e}")
        # Fallback to basic relationships
        AnalysisResult.user = relationship("User", back_populates="analysis_history", 
                                         foreign_keys=[AnalysisResult.user_id])
        AnalysisResult.doctor_reviews = relationship("DoctorCaseReview", back_populates="analysis_result", 
                                                    cascade="all, delete-orphan")
        User.case_reviews_made = relationship("DoctorCaseReview", back_populates="doctor") 