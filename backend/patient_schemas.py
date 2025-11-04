"""
Patient Management Schemas for DermaDetectAISkinAI
Pydantic models for patient data validation and API responses.
"""

from pydantic import BaseModel, EmailStr, validator
from typing import Optional, List, Dict, Any
from datetime import datetime, date
from enum import Enum

class GenderEnum(str, Enum):
    MALE = "male"
    FEMALE = "female"
    OTHER = "other"
    PREFER_NOT_TO_SAY = "prefer_not_to_say"

class RelationshipTypeEnum(str, Enum):
    PRIMARY_CARE = "primary_care"
    CONSULTING = "consulting"
    REFERRAL = "referral"

class SmokingStatusEnum(str, Enum):
    NEVER = "never"
    FORMER = "former"
    CURRENT = "current"
    UNKNOWN = "unknown"

class AlcoholUseEnum(str, Enum):
    NONE = "none"
    OCCASIONAL = "occasional"
    REGULAR = "regular"
    HEAVY = "heavy"
    UNKNOWN = "unknown"

# Patient Creation and Update Schemas
class PatientCreateRequest(BaseModel):
    """Schema for creating a new patient"""
    # Required fields
    first_name: str
    last_name: str
    
    # Optional basic information
    date_of_birth: Optional[date] = None
    gender: Optional[GenderEnum] = None
    phone_number: Optional[str] = None
    email: Optional[EmailStr] = None
    
    # Optional medical information
    primary_language: str = "English"
    emergency_contact_name: Optional[str] = None
    emergency_contact_phone: Optional[str] = None
    
    # Optional address
    address_line1: Optional[str] = None
    address_line2: Optional[str] = None
    city: Optional[str] = None
    state_province: Optional[str] = None
    postal_code: Optional[str] = None
    country: Optional[str] = None
    
    # Optional medical history
    allergies: Optional[List[str]] = []
    current_medications: Optional[List[str]] = []
    medical_conditions: Optional[List[str]] = []
    skin_conditions_history: Optional[List[str]] = []
    smoking_status: Optional[SmokingStatusEnum] = SmokingStatusEnum.UNKNOWN
    alcohol_use: Optional[AlcoholUseEnum] = AlcoholUseEnum.UNKNOWN
    occupation: Optional[str] = None
    
    @validator('first_name', 'last_name')
    def validate_names(cls, v):
        if not v or len(v.strip()) < 1:
            raise ValueError('Name cannot be empty')
        return v.strip().title()
    
    @validator('phone_number')
    def validate_phone(cls, v):
        if v and len(v.replace(' ', '').replace('-', '').replace('(', '').replace(')', '')) < 10:
            raise ValueError('Phone number must be at least 10 digits')
        return v

class PatientUpdateRequest(BaseModel):
    """Schema for updating patient information"""
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    date_of_birth: Optional[date] = None
    gender: Optional[GenderEnum] = None
    phone_number: Optional[str] = None
    email: Optional[EmailStr] = None
    primary_language: Optional[str] = None
    emergency_contact_name: Optional[str] = None
    emergency_contact_phone: Optional[str] = None
    address_line1: Optional[str] = None
    address_line2: Optional[str] = None
    city: Optional[str] = None
    state_province: Optional[str] = None
    postal_code: Optional[str] = None
    country: Optional[str] = None
    is_active: Optional[bool] = None

# Patient Response Schemas
class PatientSummary(BaseModel):
    """Brief patient information for lists"""
    id: int
    full_name: str
    age: Optional[int]
    gender: Optional[str]
    medical_record_number: Optional[str]
    last_analysis_date: Optional[datetime]
    total_analyses: int
    
    class Config:
        from_attributes = True

class PatientDetails(BaseModel):
    """Complete patient information"""
    id: int
    first_name: str
    last_name: str
    full_name: str
    date_of_birth: Optional[date]
    age: Optional[int]
    gender: Optional[str]
    phone_number: Optional[str]
    email: Optional[str]
    medical_record_number: Optional[str]
    primary_language: str
    emergency_contact_name: Optional[str]
    emergency_contact_phone: Optional[str]
    
    # Address
    address_line1: Optional[str]
    address_line2: Optional[str]
    city: Optional[str]
    state_province: Optional[str]
    postal_code: Optional[str]
    country: Optional[str]
    
    # System fields
    created_at: datetime
    updated_at: datetime
    is_active: bool
    
    # Statistics
    total_analyses: int
    last_analysis_date: Optional[datetime]
    
    class Config:
        from_attributes = True

class PatientMedicalHistoryResponse(BaseModel):
    """Patient's medical history"""
    patient_id: int
    allergies: List[str]
    current_medications: List[str]
    medical_conditions: List[str]
    surgical_history: List[str]
    family_history: List[str]
    skin_conditions_history: List[str]
    previous_skin_treatments: List[str]
    skin_allergies: List[str]
    smoking_status: Optional[str]
    alcohol_use: Optional[str]
    occupation: Optional[str]
    updated_at: datetime
    
    class Config:
        from_attributes = True

# Doctor-Patient Relationship Schemas
class DoctorPatientRelationshipResponse(BaseModel):
    """Doctor-patient relationship information"""
    id: int
    doctor_id: int
    patient_id: int
    relationship_type: str
    assigned_date: datetime
    is_active: bool
    notes: Optional[str]
    
    class Config:
        from_attributes = True

# Analysis Integration Schemas
class PatientAnalysisRequest(BaseModel):
    """Request to start analysis for a specific patient"""
    patient_id: int
    analysis_type: str = "standard"  # standard, follow_up, consultation
    notes: Optional[str] = None

class PatientSelectionRequest(BaseModel):
    """Request for doctor to select patient before analysis"""
    is_new_patient: bool
    patient_id: Optional[int] = None  # Required if is_new_patient is False
    new_patient_data: Optional[PatientCreateRequest] = None  # Required if is_new_patient is True

# Response Schemas
class PatientListResponse(BaseModel):
    """Response containing list of doctor's patients"""
    success: bool
    patients: List[PatientSummary]
    total_count: int
    page: int
    per_page: int
    
class PatientCreateResponse(BaseModel):
    """Response after creating a new patient"""
    success: bool
    patient: PatientDetails
    message: str

class PatientSelectionResponse(BaseModel):
    """Response after patient selection"""
    success: bool
    patient: PatientDetails
    is_new_patient: bool
    message: str

# Dashboard Schemas
class DoctorDashboardPatientStats(BaseModel):
    """Patient statistics for doctor dashboard"""
    total_patients: int
    new_patients_this_month: int
    active_patients: int
    patients_with_recent_analyses: int
    upcoming_follow_ups: int

class RecentPatientActivity(BaseModel):
    """Recent patient activity for dashboard"""
    patient_id: int
    patient_name: str
    activity_type: str  # new_analysis, follow_up, update
    activity_date: datetime
    analysis_id: Optional[int] = None
