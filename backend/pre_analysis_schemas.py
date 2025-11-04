# Pre-Analysis Schemas for Questions-First Flow
# Static questions collection before image capture

from pydantic import BaseModel, Field
from typing import List, Dict, Optional, Any
from datetime import datetime
import time

# === Static Question Models ===

class StaticQuestion(BaseModel):
    """Model for a static question presented before image capture"""
    question_id: str
    question_text: str
    options: List[str]
    is_mandatory: bool = False
    allow_multiple_selection: bool = False
    allow_other_option: bool = False
    other_placeholder: Optional[str] = None
    rationale: str

class StaticQuestionsResponse(BaseModel):
    """Response containing all static questions to be asked before image capture"""
    success: bool
    questions: List[StaticQuestion]
    total_questions: int
    estimated_time_minutes: int = 2
    instructions: str = "Please answer these questions to help us provide more accurate analysis"
    timestamp: float = Field(default_factory=lambda: time.time())

# === Static Answers Models ===

class StaticAnswer(BaseModel):
    """Model for a user's answer to a static question"""
    question_id: str
    answer: List[str]  # Always list to handle multiple selection
    other_text: Optional[str] = None  # For "other" option text

class StaticAnswersRequest(BaseModel):
    """Request containing user's answers to static questions"""
    answers: List[StaticAnswer]
    session_id: Optional[str] = None
    user_id: Optional[str] = None

# === Enhanced Analysis Request (Modified) ===

class EnhancedSkinAnalysisRequest(BaseModel):
    """Enhanced analysis request that includes static context"""
    # Original image data
    image: str  # Base64 encoded image
    includeHeatmap: Optional[bool] = True
    detectionThreshold: Optional[float] = 0.5
    isUploadedImage: Optional[bool] = False
    
    # NEW: Static context from pre-analysis
    session_id: Optional[str] = None
    static_answers: Optional[List[StaticAnswer]] = None

    
    # Existing optional fields
    userId: Optional[str] = None
    age: Optional[int] = None
    gender: Optional[str] = None
    skinConcerns: Optional[List[str]] = None
    deviceInfo: Optional[Dict[str, Any]] = None
    screenSize: Optional[Dict[str, Any]] = None
    browserInfo: Optional[str] = None
    location: Optional[Dict[str, float]] = None
    lightingCondition: Optional[str] = None
    focusAreas: Optional[List[str]] = None

# === Targeted Questions Models ===

class TargetedQuestion(BaseModel):
    """Model for targeted questions generated after initial diagnosis"""
    question_id: str
    question_text: str
    options: List[str]
    rationale: str
    related_to_diagnosis: str  # Which suspect diagnosis this question helps confirm/rule out
    priority: int = 1  # 1=high, 2=medium, 3=low

class TargetedQuestionsRequest(BaseModel):
    """Request for generating targeted questions"""
    session_id: str
    # REMOVED: initial_diagnosis is now retrieved from the session on the backend
    # initial_diagnosis: InitialDiagnosis

class TargetedQuestionsResponse(BaseModel):
    """Response containing targeted questions for refinement"""
    success: bool
    questions: List[TargetedQuestion]
    reasoning: str
    total_questions: int
    estimated_completion_time: int = 3  # minutes
    error: Optional[str] = None
    timestamp: float = Field(default_factory=lambda: time.time())

# === Final Diagnosis Models ===

class FinalDiagnosisRequest(BaseModel):
    """Request for final diagnosis generation"""
    session_id: str
    targeted_answers: List[StaticAnswer]  # Reuse same answer format

class FinalCondition(BaseModel):
    """Final diagnosed condition with comprehensive details"""
    condition_name: str
    confidence: float  # 0.0 to 1.0
    severity: str  # "mild", "moderate", "severe"
    description: str
    medical_reasoning: str
    supporting_evidence: List[str]
    differential_considerations: List[str]

class TreatmentRecommendation(BaseModel):
    """Treatment recommendation with specific steps"""
    category: str  # "immediate", "short_term", "long_term", "lifestyle"
    recommendations: List[str]
    products: List[str]
    warnings: List[str]
    follow_up_timeline: str

class FinalDiagnosis(BaseModel):
    """Comprehensive final diagnosis"""
    primary_condition: FinalCondition
    secondary_conditions: List[FinalCondition] = []
    overall_confidence: float
    diagnostic_summary: str
    key_findings: List[str]

class TreatmentPlan(BaseModel):
    """Comprehensive treatment plan"""
    immediate_steps: List[str]
    treatment_categories: List[TreatmentRecommendation]
    lifestyle_modifications: List[str]
    when_to_see_doctor: List[str]
    follow_up_schedule: str
    important_warnings: List[str]

class FinalDiagnosisResponse(BaseModel):
    """Response containing final diagnosis and treatment plan"""
    success: bool
    final_diagnosis: Optional[FinalDiagnosis] = None
    treatment_plan: Optional[TreatmentPlan] = None
    session_summary: Dict[str, Any]  # Summary of entire diagnostic session
    confidence_metrics: Dict[str, float]
    error: Optional[str] = None
    timestamp: float = Field(default_factory=lambda: time.time())

# === Session Management ===

class DiagnosticSession(BaseModel):
    """Model for tracking the complete diagnostic session"""
    session_id: str
    user_id: Optional[str] = None
    created_at: datetime
    current_stage: str  # "static_questions", "image_capture", "initial_diagnosis", "targeted_questions", "final_diagnosis", "complete"
    static_answers: Optional[List[StaticAnswer]] = None
    # REMOVED: Obsolete field from incorrect pre-diagnosis flow
    # initial_diagnosis: Optional[InitialDiagnosis] = None
    image_data: Optional[str] = None
    image_analysis_result: Optional[Dict[str, Any]] = None
    targeted_answers: Optional[List[StaticAnswer]] = None
    final_diagnosis: Optional[FinalDiagnosis] = None
    treatment_plan: Optional[TreatmentPlan] = None
    completed_at: Optional[datetime] = None
