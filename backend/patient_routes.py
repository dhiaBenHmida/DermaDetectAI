"""
Patient Management API Routes for DermaDetectAISkinAI
Handles patient CRUD operations, doctor-patient relationships, and medical history.
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import and_, func, desc
from typing import List, Optional
from datetime import datetime, timedelta
import logging
import json

from database import get_db
from rbac import get_current_user
from models import User, AnalysisResult
from patient_models import Patient, DoctorPatientRelationship, PatientMedicalHistory
from patient_schemas import (
    PatientCreateRequest, PatientUpdateRequest, PatientSelectionRequest,
    PatientDetails, PatientSummary, PatientListResponse, PatientCreateResponse,
    PatientSelectionResponse, PatientMedicalHistoryResponse,
    DoctorDashboardPatientStats, RecentPatientActivity
)

router = APIRouter(
    prefix="/api/patients",
    tags=["Patient Management"]
)

def generate_medical_record_number() -> str:
    """Generate a unique medical record number"""
    import uuid
    timestamp = datetime.now().strftime("%Y%m%d")
    unique_id = str(uuid.uuid4())[:8].upper()
    return f"MRN-{timestamp}-{unique_id}"

def serialize_list_field(data: List[str]) -> str:
    """Convert list to JSON string for storage"""
    return json.dumps(data) if data else "[]"

def deserialize_list_field(data: Optional[str]) -> List[str]:
    """Convert JSON string back to list"""
    if not data:
        return []
    try:
        return json.loads(data)
    except (json.JSONDecodeError, TypeError):
        return []

# === PATIENT SELECTION AND CREATION ===

@router.post("/select", response_model=PatientSelectionResponse, summary="Select or Create Patient", description="Doctor selects existing patient or creates new one before analysis")
async def select_or_create_patient(
    request: PatientSelectionRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Handles patient selection flow for doctors before starting analysis.
    Either selects existing patient or creates new one.
    """
    try:
        # Verify user is a doctor
        if current_user.role not in ["doctor", "admin", "super_admin"]:
            raise HTTPException(status_code=403, detail="Only doctors can manage patients")
        
        if request.is_new_patient:
            # Create new patient
            if not request.new_patient_data:
                raise HTTPException(status_code=400, detail="Patient data required for new patient")
            
            # Generate medical record number
            mrn = generate_medical_record_number()
            
            # Create patient record
            new_patient = Patient(
                first_name=request.new_patient_data.first_name,
                last_name=request.new_patient_data.last_name,
                date_of_birth=request.new_patient_data.date_of_birth,
                gender=request.new_patient_data.gender.value if request.new_patient_data.gender else None,
                phone_number=request.new_patient_data.phone_number,
                email=request.new_patient_data.email,
                medical_record_number=mrn,
                primary_language=request.new_patient_data.primary_language,
                emergency_contact_name=request.new_patient_data.emergency_contact_name,
                emergency_contact_phone=request.new_patient_data.emergency_contact_phone,
                address_line1=request.new_patient_data.address_line1,
                address_line2=request.new_patient_data.address_line2,
                city=request.new_patient_data.city,
                state_province=request.new_patient_data.state_province,
                postal_code=request.new_patient_data.postal_code,
                country=request.new_patient_data.country,
                created_by_doctor_id=current_user.id
            )
            
            db.add(new_patient)
            db.flush()  # Get the patient ID
            
            # Create doctor-patient relationship
            relationship = DoctorPatientRelationship(
                doctor_id=current_user.id,
                patient_id=new_patient.id,
                relationship_type="primary_care"
            )
            db.add(relationship)
            
            # Create medical history if provided
            if any([
                request.new_patient_data.allergies,
                request.new_patient_data.current_medications,
                request.new_patient_data.medical_conditions,
                request.new_patient_data.skin_conditions_history
            ]):
                medical_history = PatientMedicalHistory(
                    patient_id=new_patient.id,
                    allergies=serialize_list_field(request.new_patient_data.allergies),
                    current_medications=serialize_list_field(request.new_patient_data.current_medications),
                    medical_conditions=serialize_list_field(request.new_patient_data.medical_conditions),
                    skin_conditions_history=serialize_list_field(request.new_patient_data.skin_conditions_history),
                    smoking_status=request.new_patient_data.smoking_status.value if request.new_patient_data.smoking_status else None,
                    alcohol_use=request.new_patient_data.alcohol_use.value if request.new_patient_data.alcohol_use else None,
                    occupation=request.new_patient_data.occupation,
                    updated_by_doctor_id=current_user.id
                )
                db.add(medical_history)
            
            db.commit()
            db.refresh(new_patient)
            
            # Convert to response format
            patient_details = PatientDetails(
                id=new_patient.id,
                first_name=new_patient.first_name,
                last_name=new_patient.last_name,
                full_name=new_patient.full_name,
                date_of_birth=new_patient.date_of_birth,
                age=new_patient.age,
                gender=new_patient.gender,
                phone_number=new_patient.phone_number,
                email=new_patient.email,
                medical_record_number=new_patient.medical_record_number,
                primary_language=new_patient.primary_language,
                emergency_contact_name=new_patient.emergency_contact_name,
                emergency_contact_phone=new_patient.emergency_contact_phone,
                address_line1=new_patient.address_line1,
                address_line2=new_patient.address_line2,
                city=new_patient.city,
                state_province=new_patient.state_province,
                postal_code=new_patient.postal_code,
                country=new_patient.country,
                created_at=new_patient.created_at,
                updated_at=new_patient.updated_at,
                is_active=new_patient.is_active,
                total_analyses=0,
                last_analysis_date=None
            )
            
            logging.info(f"Doctor {current_user.id} created new patient {new_patient.id}: {new_patient.full_name}")
            
            return PatientSelectionResponse(
                success=True,
                patient=patient_details,
                is_new_patient=True,
                message=f"New patient {new_patient.full_name} created successfully"
            )
            
        else:
            # Select existing patient
            if not request.patient_id:
                raise HTTPException(status_code=400, detail="Patient ID required for existing patient")
            
            # Verify doctor has access to this patient
            relationship = db.query(DoctorPatientRelationship).filter(
                and_(
                    DoctorPatientRelationship.doctor_id == current_user.id,
                    DoctorPatientRelationship.patient_id == request.patient_id,
                    DoctorPatientRelationship.is_active == True
                )
            ).first()
            
            if not relationship:
                raise HTTPException(status_code=403, detail="Patient not found or access denied")
            
            # Get patient with analysis statistics
            patient = db.query(Patient).filter(Patient.id == request.patient_id).first()
            if not patient:
                raise HTTPException(status_code=404, detail="Patient not found")
            
            # Get analysis statistics
            analysis_stats = db.query(
                func.count(AnalysisResult.id),
                func.max(AnalysisResult.created_at)
            ).filter(AnalysisResult.patient_id == patient.id).first()
            
            total_analyses = analysis_stats[0] if analysis_stats[0] else 0
            last_analysis_date = analysis_stats[1] if analysis_stats[1] else None
            
            patient_details = PatientDetails(
                id=patient.id,
                first_name=patient.first_name,
                last_name=patient.last_name,
                full_name=patient.full_name,
                date_of_birth=patient.date_of_birth,
                age=patient.age,
                gender=patient.gender,
                phone_number=patient.phone_number,
                email=patient.email,
                medical_record_number=patient.medical_record_number,
                primary_language=patient.primary_language,
                emergency_contact_name=patient.emergency_contact_name,
                emergency_contact_phone=patient.emergency_contact_phone,
                address_line1=patient.address_line1,
                address_line2=patient.address_line2,
                city=patient.city,
                state_province=patient.state_province,
                postal_code=patient.postal_code,
                country=patient.country,
                created_at=patient.created_at,
                updated_at=patient.updated_at,
                is_active=patient.is_active,
                total_analyses=total_analyses,
                last_analysis_date=last_analysis_date
            )
            
            logging.info(f"Doctor {current_user.id} selected existing patient {patient.id}: {patient.full_name}")
            
            return PatientSelectionResponse(
                success=True,
                patient=patient_details,
                is_new_patient=False,
                message=f"Selected patient {patient.full_name}"
            )
    
    except Exception as e:
        logging.error(f"Error in patient selection: {e}")
        db.rollback()
        raise HTTPException(status_code=500, detail="Failed to process patient selection")

# === PATIENT LIST AND SEARCH ===

@router.get("/list", response_model=PatientListResponse, summary="Get Doctor's Patient List", description="Retrieve list of patients for the current doctor")
async def get_doctor_patients(
    page: int = Query(1, ge=1, description="Page number"),
    per_page: int = Query(20, ge=1, le=100, description="Items per page"),
    search: Optional[str] = Query(None, description="Search by name or MRN"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get paginated list of patients for the current doctor with search capability.
    """
    try:
        # Verify user is a doctor
        if current_user.role not in ["doctor", "admin", "super_admin"]:
            raise HTTPException(status_code=403, detail="Only doctors can view patients")
        
        # Base query for doctor's patients
        base_query = db.query(Patient).join(DoctorPatientRelationship).filter(
            and_(
                DoctorPatientRelationship.doctor_id == current_user.id,
                DoctorPatientRelationship.is_active == True,
                Patient.is_active == True
            )
        )
        
        # Apply search filter
        if search:
            search_term = f"%{search}%"
            base_query = base_query.filter(
                Patient.first_name.ilike(search_term) |
                Patient.last_name.ilike(search_term) |
                Patient.medical_record_number.ilike(search_term)
            )
        
        # Get total count
        total_count = base_query.count()
        
        # Apply pagination
        offset = (page - 1) * per_page
        patients = base_query.order_by(desc(Patient.updated_at)).offset(offset).limit(per_page).all()
        
        # Build patient summaries with analysis statistics
        patient_summaries = []
        for patient in patients:
            # Get analysis statistics
            analysis_stats = db.query(
                func.count(AnalysisResult.id),
                func.max(AnalysisResult.created_at)
            ).filter(AnalysisResult.patient_id == patient.id).first()
            
            total_analyses = analysis_stats[0] if analysis_stats[0] else 0
            last_analysis_date = analysis_stats[1] if analysis_stats[1] else None
            
            patient_summary = PatientSummary(
                id=patient.id,
                full_name=patient.full_name,
                age=patient.age,
                gender=patient.gender,
                medical_record_number=patient.medical_record_number,
                last_analysis_date=last_analysis_date,
                total_analyses=total_analyses
            )
            patient_summaries.append(patient_summary)
        
        return PatientListResponse(
            success=True,
            patients=patient_summaries,
            total_count=total_count,
            page=page,
            per_page=per_page
        )
        
    except Exception as e:
        logging.error(f"Error retrieving patient list: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve patient list")

# === PATIENT DETAILS AND UPDATES ===

@router.get("/{patient_id}", response_model=PatientDetails, summary="Get Patient Details", description="Get detailed information about a specific patient")
async def get_patient_details(
    patient_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get detailed patient information with access control."""
    try:
        # Verify access to patient
        relationship = db.query(DoctorPatientRelationship).filter(
            and_(
                DoctorPatientRelationship.doctor_id == current_user.id,
                DoctorPatientRelationship.patient_id == patient_id,
                DoctorPatientRelationship.is_active == True
            )
        ).first()
        
        if not relationship:
            raise HTTPException(status_code=403, detail="Patient not found or access denied")
        
        # Get patient
        patient = db.query(Patient).filter(Patient.id == patient_id).first()
        if not patient:
            raise HTTPException(status_code=404, detail="Patient not found")
        
        # Get analysis statistics
        analysis_stats = db.query(
            func.count(AnalysisResult.id),
            func.max(AnalysisResult.created_at)
        ).filter(AnalysisResult.patient_id == patient.id).first()
        
        total_analyses = analysis_stats[0] if analysis_stats[0] else 0
        last_analysis_date = analysis_stats[1] if analysis_stats[1] else None
        
        return PatientDetails(
            id=patient.id,
            first_name=patient.first_name,
            last_name=patient.last_name,
            full_name=patient.full_name,
            date_of_birth=patient.date_of_birth,
            age=patient.age,
            gender=patient.gender,
            phone_number=patient.phone_number,
            email=patient.email,
            medical_record_number=patient.medical_record_number,
            primary_language=patient.primary_language,
            emergency_contact_name=patient.emergency_contact_name,
            emergency_contact_phone=patient.emergency_contact_phone,
            address_line1=patient.address_line1,
            address_line2=patient.address_line2,
            city=patient.city,
            state_province=patient.state_province,
            postal_code=patient.postal_code,
            country=patient.country,
            created_at=patient.created_at,
            updated_at=patient.updated_at,
            is_active=patient.is_active,
            total_analyses=total_analyses,
            last_analysis_date=last_analysis_date
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logging.error(f"Error retrieving patient details: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve patient details")

# === DASHBOARD STATISTICS ===

@router.get("/dashboard/stats", response_model=DoctorDashboardPatientStats, summary="Get Dashboard Patient Statistics", description="Get patient statistics for doctor dashboard")
async def get_dashboard_patient_stats(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get patient statistics for doctor dashboard."""
    try:
        # Verify user is a doctor
        if current_user.role not in ["doctor", "admin", "super_admin"]:
            raise HTTPException(status_code=403, detail="Only doctors can view dashboard")
        
        # Calculate date ranges
        thirty_days_ago = datetime.utcnow() - timedelta(days=30)
        seven_days_ago = datetime.utcnow() - timedelta(days=7)
        
        # Get basic patient counts
        total_patients = db.query(Patient).join(DoctorPatientRelationship).filter(
            and_(
                DoctorPatientRelationship.doctor_id == current_user.id,
                DoctorPatientRelationship.is_active == True,
                Patient.is_active == True
            )
        ).count()
        
        # New patients this month
        new_patients_this_month = db.query(Patient).join(DoctorPatientRelationship).filter(
            and_(
                DoctorPatientRelationship.doctor_id == current_user.id,
                DoctorPatientRelationship.is_active == True,
                Patient.is_active == True,
                Patient.created_at >= thirty_days_ago
            )
        ).count()
        
        # Patients with recent analyses
        patients_with_recent_analyses = db.query(Patient.id).join(DoctorPatientRelationship).join(AnalysisResult).filter(
            and_(
                DoctorPatientRelationship.doctor_id == current_user.id,
                DoctorPatientRelationship.is_active == True,
                Patient.is_active == True,
                AnalysisResult.created_at >= seven_days_ago
            )
        ).distinct().count()
        
        return DoctorDashboardPatientStats(
            total_patients=total_patients,
            new_patients_this_month=new_patients_this_month,
            active_patients=total_patients,  # All active patients for now
            patients_with_recent_analyses=patients_with_recent_analyses,
            upcoming_follow_ups=0  # To be implemented with appointment system
        )
        
    except Exception as e:
        logging.error(f"Error retrieving dashboard stats: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve dashboard statistics")
