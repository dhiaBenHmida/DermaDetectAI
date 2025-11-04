from pydantic import BaseModel, Field
from typing import List, Dict, Optional, Any, Union
import time
from datetime import datetime

# === Core Data Structures ===

class SkinAnalysisRequest(BaseModel):
    """Request model for skin analysis endpoint."""
    image: str = Field(..., description="Base64 encoded image")
    includeHeatmap: Optional[bool] = Field(True, description="Include heatmap in response")
    detectionThreshold: Optional[float] = Field(0.5, ge=0.0, le=1.0, description="Detection threshold")
    isUploadedImage: Optional[bool] = Field(False, description="Whether image was uploaded vs captured")
    
    # Context from questions-first flow
    session_id: Optional[str] = Field(None, description="Session ID from pre-analysis")
    static_context: Optional[Dict[str, Any]] = Field(None, description="Static context from questionnaire")
    
    # Patient management (for doctors)
    patient_id: Optional[int] = Field(None, description="Patient ID if analysis is for specific patient")
    
    # User information
    userId: Optional[str] = Field(None, description="User ID")
    age: Optional[int] = Field(None, ge=0, le=120, description="Patient age")
    gender: Optional[str] = Field(None, description="Patient gender")
    skinConcerns: Optional[List[str]] = Field(default_factory=list, description="Skin concerns")
    
    # Device metadata
    deviceInfo: Optional[Dict[str, str]] = Field(default_factory=dict, description="Device information")
    screenSize: Optional[Dict[str, int]] = Field(default_factory=dict, description="Screen size")
    browserInfo: Optional[str] = Field(None, description="Browser information")
    
    # Analysis metadata
    retryAttempt: Optional[int] = Field(1, description="Retry attempt number")
    maxRetries: Optional[int] = Field(3, description="Maximum retry attempts")
    lightingCondition: Optional[str] = Field(None, description="Detected lighting condition")

class FaceMeshPoint(BaseModel):
    """Represents a single point from the face mesh landmark detection."""
    x: float
    y: float
    z: Optional[float] = None

class SkinCondition(BaseModel):
    """Detailed information about a detected skin condition."""
    id: str  # Unique identifier for the condition (e.g., "acne_vulgaris")
    name: str # Human-readable name (e.g., "Acne Vulgaris")
    probability: float = Field(..., ge=0.0, le=1.0) # Confidence score from the model
    description: str # General description of the condition
    recommendations: List[str] # List of general advice or skincare recommendations
    severity: str = Field(..., pattern="^(low|medium|high)$") # Categorical severity
    affectedAreas: List[FaceMeshPoint] # Estimated areas on the face mesh where the condition is present
    treatmentOptions: List[Dict[str, str]] = Field(default_factory=list) # Potential treatments (e.g., {"name": "Benzoyl Peroxide", "type": "topical"})
    medicalTerms: List[str] = Field(default_factory=list) # Relevant medical terminology

class HeatmapData(BaseModel):
    """Data required to render a heatmap overlay, likely related to condition severity or location."""
    points: List[FaceMeshPoint] # Points corresponding to intensities
    intensities: List[float] # Intensity values at each point (e.g., probability, severity score)
    colorMap: Optional[str] = "default" # Optional identifier for the color mapping scheme

class RecommendedProduct(BaseModel):
    """Information about a recommended skincare product."""
    name: str
    price: Optional[float] = None # Price might be optional or fetched later
    description: str
    ingredients: List[str]
    forConditions: List[str] # List of condition IDs this product is suitable for
    imageUrl: Optional[str] = None

# Doctor Case Review Schemas
class DoctorCaseReviewBase(BaseModel):
    comment: Optional[str] = None
    tags: Optional[List[str]] = None
    verification_status: Optional[str] = None
    priority_level: Optional[str] = "normal"
    follow_up_required: Optional[bool] = False
    follow_up_notes: Optional[str] = None

class DoctorCaseReviewCreate(DoctorCaseReviewBase):
    pass

class DoctorCaseReviewResponse(DoctorCaseReviewBase):
    id: int
    analysis_id: int
    doctor_id: int
    reviewed_at: datetime

    class Config:
        from_attributes = True

# Define DominantColor model for skin tone analysis
class DominantColor(BaseModel):
    """Represents a dominant color found in the skin analysis."""
    color: str  # Hex color value
    percent: str  # Percentage as string (e.g., "0.67")

# Define a model for the detailed skin tone analysis
class SkinToneDetail(BaseModel):
    """Detailed information about the skin tone analysis."""
    fitzpatrick_type: Optional[str] = None  # Fitzpatrick skin type (I-VI)
    perla_type: Optional[str] = None  # PERLA classification
    dominant_colors: List[Dict[str, str]] = []  # List of dominant colors found in the skin
    ita_value: Optional[float] = None  # Individual Typology Angle value
    l_value: Optional[float] = None  # L* value from the Lab color space
    accuracy: float = 0.0  # Confidence in the analysis (0-100)

# === API Request/Response Models ===
# Note: SkinAnalysisRequest is already defined above, using that definition

class SkinAnalysisResult(BaseModel):
    """Defines the structure of the successful data payload within the analysis response."""
    conditions: List[SkinCondition]
    heatmapData: Optional[HeatmapData] = None
    originalImage: str # Base64 encoded original image (or a reference/URL)
    processedImage: Optional[str] = None # Base64 encoded image with visualizations (or reference)
    faceDetected: bool = True # Flag indicating if a face was successfully detected
    faceMeshPoints: Optional[List[FaceMeshPoint]] = None
    skinType: Optional[str] = None # Predicted skin type (e.g., 'oily', 'dry', 'combination')
    skinTone: Optional[str] = None # Predicted skin tone (hex color code)
    skintoneDetail: Optional[Dict[str, Any]] = None # Detailed skin tone analysis results
    summary: str # A textual summary of the analysis findings
    analysisTime: float # Time taken for the analysis in seconds
    recommendedProducts: Optional[List[RecommendedProduct]] = None

# --- MedGemma Enhanced Schemas ---

# Nested model for the primary diagnosis details, reflecting the AI's output structure
class PrimaryDiagnosisDetail(BaseModel):
    condition: str
    confidence: float  # Changed from str to float for consistency
    assessment_summary: str  # Added for the new, richer format
    detailed_reasoning: str  # Renamed from 'reasoning'

# Nested model for severity assessment
class SeverityAssessmentDetail(BaseModel):
    level: str
    criteria: str

# Nested model for the critical review of the initial AI analysis
class CriticalReviewDetail(BaseModel):
    evaluation: str
    justification: str
    refined_differential_diagnoses: Optional[List[str]] = Field(default_factory=list)

# Initial Assessment Schema (for initial_assessment prompt)
class PreliminaryAssessmentDetail(BaseModel):
    most_likely_condition: str
    confidence: float
    assessment_summary: str
    detailed_reasoning: str

class ImageQualityCheck(BaseModel):
    image_clarity: str
    skin_visibility: str
    diagnostic_value: str
    quality_notes: str

class ObservableFeatures(BaseModel):
    skin_type_indicators: str
    phototype_estimation: str
    primary_lesions: str
    distribution_pattern: str
    secondary_features: str
    severity_assessment: str

class ClinicalCorrelationNeeded(BaseModel):
    foundation_model_confidence: float
    patient_context_impact: str
    diagnostic_certainty: str

class MedGemmaInitialAssessment(BaseModel):
    preliminary_assessment: PreliminaryAssessmentDetail
    image_quality_check: ImageQualityCheck
    observable_features: ObservableFeatures
    differential_possibilities: List[str]
    required_patient_input: List[str]
    clinical_correlation_needed: ClinicalCorrelationNeeded

# Question Generation Schema (for question_generation prompt)
class QuestionObject(BaseModel):
    question_text: str
    options: List[str]
    rationale: str

# For question_generation, use List[QuestionObject] directly since it returns an array

# Final Diagnosis Schema (for diagnosis prompt)
class MedGemmaDiagnosis(BaseModel):
    primary_diagnosis: PrimaryDiagnosisDetail
    visual_key_features: List[str]
    severity_assessment: SeverityAssessmentDetail
    critical_review_of_initial_ai: CriticalReviewDetail
    final_clinical_notes: str


class TopicalTreatmentDetail(BaseModel):
    medication: str
    concentration: str
    frequency: str
    application_instructions: Optional[str] = None

class SystemicTreatmentDetail(BaseModel):
    medication: str
    dosing: str
    monitoring: Optional[str] = None

class TopicalTherapy(BaseModel):
    first_line: Union[str, TopicalTreatmentDetail]
    second_line: Union[str, TopicalTreatmentDetail]
    application_instructions: str

class SystemicTherapy(BaseModel):
    indication: str
    first_line: Union[str, SystemicTreatmentDetail]
    monitoring: str

class SkincareRoutineDetail(BaseModel):
    morning: str
    evening: str

class AdjunctiveTherapy(BaseModel):
    skincare_routine: Union[str, SkincareRoutineDetail]
    lifestyle_modifications: str
    cosmetic_considerations: str

class FollowUpCare(BaseModel):
    initial_follow_up: str
    monitoring_parameters: str
    duration_of_treatment: str
    referral_criteria: str

class PatientEducation(BaseModel):
    key_points: List[str]
    warning_signs: List[str]
    prognosis: str

class MedGemmaTreatment(BaseModel):
    topical_therapy: TopicalTherapy
    systemic_therapy: SystemicTherapy
    adjunctive_therapy: AdjunctiveTherapy
    follow_up_care: FollowUpCare
    patient_education: PatientEducation
    active_agents: List[str] = Field(default_factory=list)  # Specific molecules/compounds for external database lookup

class EnhancedAnalysisResult(SkinAnalysisResult):
    medgemma_diagnosis: Optional[MedGemmaDiagnosis] = None  # Updated to match frontend expectation
    medgemma_treatment: Optional[MedGemmaTreatment] = None
    chatbot_questions: Optional[Dict[str, Any]] = None  # Chatbot questions integrated in pipeline

# === History Models ===

class AnalysisHistoryItem(BaseModel):
    """Model for an individual item in the analysis history."""
    id: int
    user_id: str
    created_at: str  # ISO format string of the datetime
    summary: str
    face_detected: bool
    num_conditions: int

class AnalysisHistoryResponse(BaseModel):
    """Specific response model for the analysis history endpoint."""
    success: bool
    data: Optional[List[AnalysisHistoryItem]] = None
    error: Optional[str] = None
    timestamp: float = Field(default_factory=lambda: time.time())

# === Auth Models ===

class UserLoginRequest(BaseModel):
    """Request model for user login."""
    email: str

class TokenResponse(BaseModel):
    """Response model for successful authentication."""
    access_token: str
    token_type: str
    user_id: str
    role: str

# === Doctor Management Models ===

class CreateDoctorRequest(BaseModel):
    """Request model for creating a new doctor."""
    email: str = Field(..., description="Doctor's email address")
    first_name: str = Field(..., min_length=1, max_length=50, description="Doctor's first name")
    last_name: str = Field(..., min_length=1, max_length=50, description="Doctor's last name")
    specialization: Optional[str] = Field(None, max_length=100, description="Medical specialization")
    license_number: Optional[str] = Field(None, max_length=50, description="Medical license number")
    phone: Optional[str] = Field(None, max_length=20, description="Phone number")
    is_active: bool = Field(True, description="Whether the doctor account is active")

class UpdateDoctorRequest(BaseModel):
    """Request model for updating an existing doctor."""
    email: Optional[str] = Field(None, description="Doctor's email address")
    first_name: Optional[str] = Field(None, min_length=1, max_length=50, description="Doctor's first name")
    last_name: Optional[str] = Field(None, min_length=1, max_length=50, description="Doctor's last name")
    specialization: Optional[str] = Field(None, max_length=100, description="Medical specialization")
    license_number: Optional[str] = Field(None, max_length=50, description="Medical license number")
    phone: Optional[str] = Field(None, max_length=20, description="Phone number")
    is_active: Optional[bool] = Field(None, description="Whether the doctor account is active")

class DoctorResponse(BaseModel):
    """Response model for doctor information."""
    id: int
    email: str
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    specialization: Optional[str] = None
    license_number: Optional[str] = None
    phone: Optional[str] = None
    role: str
    is_active: bool
    created_at: str
    updated_at: Optional[str] = None
    last_login: Optional[str] = None
    
    class Config:
        from_attributes = True

class DoctorListResponse(BaseModel):
    """Response model for listing doctors."""
    success: bool
    data: Optional[List[DoctorResponse]] = None
    error: Optional[str] = None
    timestamp: float = Field(default_factory=lambda: time.time())
    total_count: Optional[int] = None

class DoctorDetailResponse(BaseModel):
    """Response model for single doctor details."""
    success: bool
    data: Optional[DoctorResponse] = None
    error: Optional[str] = None
    timestamp: float = Field(default_factory=lambda: time.time())

# === API Response Schemas ===
class ApiResponse(BaseModel):
    """Standard API response envelope."""
    success: bool
    data: Optional[Union[
        SkinAnalysisResult, 
        EnhancedAnalysisResult,
        List[AnalysisHistoryItem], 
        List[SkinCondition], 
        List[RecommendedProduct],
        TokenResponse,
        DoctorResponse,
        List[DoctorResponse],
        DoctorCaseReviewResponse,
        Dict[str, Any]
    ]] = None
    error: Optional[str] = None
    timestamp: float = Field(default_factory=lambda: time.time())
    analysis_id: Optional[int] = None
    user_id: Optional[str] = None 