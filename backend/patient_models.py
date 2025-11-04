"""
Patient Management Models for DermaDetectAISkinAI
Handles patient records, doctor-patient relationships, and medical history.
"""

from sqlalchemy import Column, Integer, String, DateTime, Text, Boolean, ForeignKey, Date
from sqlalchemy.orm import relationship
from sqlalchemy.ext.declarative import declarative_base
from datetime import datetime, date
from typing import Optional
from database import Base

class Patient(Base):
    """Patient information and medical records"""
    __tablename__ = "patients"
    
    id = Column(Integer, primary_key=True, index=True)
    
    # Basic Information
    first_name = Column(String(100), nullable=False)
    last_name = Column(String(100), nullable=False)
    date_of_birth = Column(Date, nullable=True)
    gender = Column(String(20), nullable=True)  # Male, Female, Other, Prefer not to say
    phone_number = Column(String(20), nullable=True)
    email = Column(String(255), nullable=True)
    
    # Medical Information
    medical_record_number = Column(String(50), unique=True, nullable=True)
    primary_language = Column(String(50), default="English")
    emergency_contact_name = Column(String(200), nullable=True)
    emergency_contact_phone = Column(String(20), nullable=True)
    
    # Address Information
    address_line1 = Column(String(255), nullable=True)
    address_line2 = Column(String(255), nullable=True)
    city = Column(String(100), nullable=True)
    state_province = Column(String(100), nullable=True)
    postal_code = Column(String(20), nullable=True)
    country = Column(String(100), nullable=True)
    
    # System Information
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    is_active = Column(Boolean, default=True)
    created_by_doctor_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    # Relationships
    created_by_doctor = relationship("User", back_populates="created_patients")
    doctor_patient_relationships = relationship("DoctorPatientRelationship", back_populates="patient")
    analysis_results = relationship("AnalysisResult", back_populates="patient")
    medical_history_entries = relationship("PatientMedicalHistory", back_populates="patient")
    
    @property
    def full_name(self) -> str:
        """Get patient's full name"""
        return f"{self.first_name} {self.last_name}"
    
    @property
    def age(self) -> Optional[int]:
        """Calculate patient's age from date of birth"""
        if not self.date_of_birth:
            return None
        today = date.today()
        return today.year - self.date_of_birth.year - ((today.month, today.day) < (self.date_of_birth.month, self.date_of_birth.day))
    
    def __repr__(self):
        return f"<Patient(id={self.id}, name='{self.full_name}', mrn='{self.medical_record_number}')>"


class DoctorPatientRelationship(Base):
    """Many-to-many relationship between doctors and patients"""
    __tablename__ = "doctor_patient_relationships"
    
    id = Column(Integer, primary_key=True, index=True)
    doctor_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    patient_id = Column(Integer, ForeignKey("patients.id"), nullable=False)
    
    # Relationship details
    relationship_type = Column(String(50), default="primary_care")  # primary_care, consulting, referral
    assigned_date = Column(DateTime, default=datetime.utcnow)
    is_active = Column(Boolean, default=True)
    notes = Column(Text, nullable=True)
    
    # Relationships
    doctor = relationship("User", back_populates="patient_relationships")
    patient = relationship("Patient", back_populates="doctor_patient_relationships")
    
    def __repr__(self):
        return f"<DoctorPatientRelationship(doctor_id={self.doctor_id}, patient_id={self.patient_id}, type='{self.relationship_type}')>"


class PatientMedicalHistory(Base):
    """Patient's medical history and ongoing conditions"""
    __tablename__ = "patient_medical_history"
    
    id = Column(Integer, primary_key=True, index=True)
    patient_id = Column(Integer, ForeignKey("patients.id"), nullable=False)
    
    # Medical History
    allergies = Column(Text, nullable=True)  # JSON string of allergies
    current_medications = Column(Text, nullable=True)  # JSON string of medications
    medical_conditions = Column(Text, nullable=True)  # JSON string of conditions
    surgical_history = Column(Text, nullable=True)  # JSON string of surgeries
    family_history = Column(Text, nullable=True)  # JSON string of family history
    
    # Skin-specific history
    skin_conditions_history = Column(Text, nullable=True)
    previous_skin_treatments = Column(Text, nullable=True)
    skin_allergies = Column(Text, nullable=True)
    
    # Social history
    smoking_status = Column(String(50), nullable=True)  # never, former, current
    alcohol_use = Column(String(50), nullable=True)  # none, occasional, regular, heavy
    occupation = Column(String(200), nullable=True)
    
    # System fields
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    updated_by_doctor_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    # Relationships
    patient = relationship("Patient", back_populates="medical_history_entries")
    updated_by_doctor = relationship("User")
    
    def __repr__(self):
        return f"<PatientMedicalHistory(patient_id={self.patient_id}, updated={self.updated_at})>"


# Update existing User model to include patient relationships
# This would be added to the existing User class in models.py
"""
class User(Base):
    # ... existing fields ...
    
    # New relationships for patient management
    created_patients = relationship("Patient", back_populates="created_by_doctor")
    patient_relationships = relationship("DoctorPatientRelationship", back_populates="doctor")
"""
