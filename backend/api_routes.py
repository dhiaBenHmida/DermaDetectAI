import time
import json
from typing import List, Dict, Optional, Any
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, File, UploadFile, status, Form, Request, Header, Body
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from sqlalchemy import text, cast, Integer, func
import base64
import logging

# --- Project Imports (Simplified) ---
# Schemas for request/response validation
from schemas import (
    SkinAnalysisRequest, ApiResponse, 
    RecommendedProduct as RecommendedProductSchema, SkinCondition as SkinConditionSchema, # Use schema names
    EnhancedAnalysisResult,
    AnalysisHistoryResponse, # Import the new specific response model
    AnalysisHistoryItem,
    CreateDoctorRequest, UpdateDoctorRequest, DoctorResponse, DoctorListResponse, DoctorDetailResponse,
    DoctorCaseReviewCreate
)

# NEW: Pre-analysis schemas for questions-first flow
from pre_analysis_schemas import (
    StaticQuestionsResponse, StaticAnswersRequest, TargetedQuestionsRequest, TargetedQuestionsResponse,
    FinalDiagnosisRequest, FinalDiagnosisResponse
)

# Database dependency and ORM model
from database import get_db, SessionLocal # Import SessionLocal if needed directly (e.g., health check)
from models import AnalysisResult, User, DoctorCaseReview # Import the DB model and User model
# RBAC imports
from rbac import require_admin, require_doctor_or_admin, require_super_admin, require_admin_or_super, get_current_user, is_super_admin, can_manage_user_role
# Core analysis logic
from analysis_logic import perform_skin_analysis  # <-- ADDED
# Image processing helper
from image_processing import decode_base64_image
# Mock data (for endpoints that return it directly)
from mock_data import SKIN_CONDITIONS, RECOMMENDED_PRODUCTS
# Config (if needed directly, e.g., version in root endpoint)
from config import API_VERSION
# Import chatbot functionality
from chatbot_pipeline import start_interactive_diagnosis, continue_conversation_progressive # <-- MOVE
from chatbot_session_manager import get_chatbot_session
# Import caching service
from cache_service import cache_service

# Helper function to update analysis with treatment data
async def update_analysis_with_treatment(analysis_id: int, treatment_data: Dict[str, Any], db: Session):
    """Update an existing analysis result with treatment recommendations."""
    try:
        analysis = db.query(AnalysisResult).filter(AnalysisResult.id == analysis_id).first()
        if analysis:
            analysis.medgemma_treatment = treatment_data
            db.commit()
            logging.info(f"Updated analysis {analysis_id} with treatment recommendations")
            return True
        else:
            logging.warning(f"Analysis {analysis_id} not found for treatment update")
            return False
    except Exception as e:
        logging.error(f"Error updating analysis {analysis_id} with treatment: {e}")
        db.rollback()
        return False

# Create an API router
router = APIRouter(
    prefix="/api", # Optional prefix for all routes in this file
    tags=["Skin Analysis"] # Tag for Swagger UI documentation
)

# --- API Endpoints ---

# Note: The root path "/" usually stays on the main app instance in main.py
# @router.get("/") ... 

@router.get("/health", summary="Health Check", description="Checks the status of the API and database connection.")
async def health_check():
    """Checks API health and database connectivity."""
    logging.info("🏥🏥🏥 HEALTH ENDPOINT CALLED - Testing logging deployment")
    db_status = "disconnected"
    try:
        # Use SessionLocal directly for a quick check without full dependency cycle
        db = SessionLocal()
        db.execute(text("SELECT 1"))
        db_status = "connected"
        db.close()
    except Exception as e:
        print(f"Health check DB connection error: {e}")
        # db_status remains "disconnected"
        
    return {"status": "healthy", "database_status": db_status, "timestamp": time.time()}

@router.get("/debug/sessions", summary="Session Debug Info", description="Returns current session state for debugging")
async def get_session_debug_info():
    """Returns debugging information about current session state."""
    try:
        from session_bridge import SessionBridge
        session_stats = SessionBridge.get_session_stats()
        return {
            "success": True,
            "session_statistics": session_stats,
            "timestamp": time.time()
        }
    except Exception as e:
        logging.error(f"Error getting session debug info: {e}")
        return {
            "success": False,
            "error": str(e),
            "timestamp": time.time()
        }

# === NEW PRE-ANALYSIS ENDPOINTS FOR QUESTIONS-FIRST FLOW ===

@router.get("/pre-analysis/questions", response_model=StaticQuestionsResponse, summary="Get Static Questions", description="Returns static questions to be asked before image capture")
async def get_static_questions():
    """
    Returns the curated list of static questions to be asked before image capture.
    These questions help provide context for more accurate initial diagnosis.
    """
    try:
        from pre_analysis_logic import PreAnalysisManager # <-- ADDED
        return PreAnalysisManager.get_static_questions()
    except Exception as e:
        logging.error(f"Error in get_static_questions: {e}")
        raise HTTPException(status_code=500, detail="Failed to load static questions")



@router.post("/targeted-questions", response_model=TargetedQuestionsResponse, summary="Generate Targeted Questions", description="Generates targeted questions based on initial diagnosis for refinement")
async def generate_targeted_questions(request: TargetedQuestionsRequest):
    """
    Generates targeted questions based on the initial diagnosis to refine the assessment.
    Uses the existing enhanced question flow system for dynamic question generation.
    """
    try:
        session_id = request.session_id
        initial_diagnosis = request.initial_diagnosis
        
        # ✅ FIX: Use SessionBridge to get unified session data
        from session_bridge import SessionBridge, get_unified_session
        unified_session = get_unified_session(session_id)
        if not unified_session or not unified_session.pre_analysis_session:
            raise HTTPException(status_code=404, detail="Pre-analysis session not found")
        
        session = unified_session.pre_analysis_session
        
        # Use the existing enhanced question flow system 
        from enhanced_question_flow import get_enhanced_question_batch_v2
        
        # Get primary diagnosis from initial assessment
        primary_diagnosis = initial_diagnosis.primary_suspects[0] if initial_diagnosis.primary_suspects else "General Skin Condition"
        confidence = 0.7 if initial_diagnosis.confidence_level == "high" else 0.5 if initial_diagnosis.confidence_level == "medium" else 0.3
        
        # MEDICAL GRADE: Get static question IDs to prevent duplication  
        static_question_ids = []
        if session.static_answers:
            static_question_ids = [answer.question_id for answer in session.static_answers]
        
        # Generate targeted questions using AI-only flow
        question_batch = await get_enhanced_question_batch_v2(
            diagnosis=primary_diagnosis,
            confidence=confidence,
            answered_questions={},  # Fresh questions for image-based refinement
            validation_response=None,
            session_id=session_id  # ✅ Pass session_id for static context access
        )
        
        # Convert to our response format
        targeted_questions = []
        for q in question_batch.questions:
            targeted_questions.append({
                "question_id": q.get("question_id", ""),
                "question_text": q.get("question_text", ""),
                "options": q.get("options", []),
                "rationale": q.get("rationale", ""),
                "related_to_diagnosis": primary_diagnosis,
                "priority": 1
            })
        
        return TargetedQuestionsResponse(
            success=True,
            questions=targeted_questions,
            reasoning=question_batch.reasoning,
            total_questions=len(targeted_questions),
            estimated_completion_time=len(targeted_questions) * 1  # 1 minute per question
        )
        
    except Exception as e:
        logging.error(f"Error in generate_targeted_questions: {e}")
        raise HTTPException(status_code=500, detail="Failed to generate targeted questions")

@router.post("/final-diagnosis", response_model=FinalDiagnosisResponse, summary="Generate Final Diagnosis", description="Generates final diagnosis and treatment plan based on all collected data")
async def generate_final_diagnosis(request: FinalDiagnosisRequest, db: Session = Depends(get_db)):
    """
    Generates the final diagnosis and comprehensive treatment plan based on:
    - Static answers (pre-image questions) 
    - Image analysis results
    - Targeted question answers
    Uses existing chatbot progressive conversation system.
    """
    try:
        from chatbot_pipeline import continue_conversation_progressive # <-- ADDED
        from session_bridge import get_unified_session # <-- ADDED

        session_id = request.session_id
        targeted_answers = request.targeted_answers
        
        # ✅ CRITICAL FIX: Use SessionBridge to ensure chatbot session exists
        unified_session = get_unified_session(session_id)
        if not unified_session:
            raise HTTPException(status_code=404, detail="Session not found")
        
        # ✅ CRITICAL FIX: Ensure chatbot session exists for conversation WITH proper image
        if not unified_session.chatbot_session:
            # Get the original image from the analysis database
            analysis_image = None
            if unified_session.pre_analysis_session and unified_session.pre_analysis_session.analysis_id:
                try:
                    # Get the analysis result to get the original image
                    analysis = db.query(AnalysisResult).filter(AnalysisResult.id == unified_session.pre_analysis_session.analysis_id).first()
                    if analysis and analysis.original_image:
                        # Decode the base64 image
                        image_data_bytes = decode_base64_image(analysis.original_image)
                        from PIL import Image
                        import io
                        analysis_image = Image.open(io.BytesIO(image_data_bytes))
                        print(f"✅ FINAL DIAGNOSIS: Retrieved original image from analysis {analysis.id}")
                    else:
                        print(f"⚠️ FINAL DIAGNOSIS: No original image found in analysis {unified_session.pre_analysis_session.analysis_id}")
                except Exception as img_error:
                    print(f"❌ FINAL DIAGNOSIS: Failed to retrieve original image: {img_error}")
            
            # Try to ensure session continuity WITH the proper image
            session_exists = ensure_session_continuity(session_id, image=analysis_image, analysis_id=unified_session.pre_analysis_session.analysis_id if unified_session.pre_analysis_session else None)
            if not session_exists:
                raise HTTPException(status_code=500, detail="Could not establish chatbot session for final diagnosis")
            
            # Refresh unified session data
            unified_session = get_unified_session(session_id)
        
        # Convert targeted answers to chatbot format
        responses = []
        for answer in targeted_answers:
            responses.append({
                "question_id": answer.question_id,
                "answer": " | ".join(answer.answer),  # Join multiple answers
                "question_index": 0  # Will be handled by chatbot system
            })
        
        # ✅ FIX: Use existing chatbot progressive conversation with proper session
        chatbot_result = await continue_conversation_progressive(session_id, responses)
        
        if not chatbot_result.get("success"):
            raise HTTPException(status_code=500, detail="Failed to generate final diagnosis through chatbot system")
        
        # ✅ CRITICAL FIX: Extract final diagnosis from chatbot result (correct key)
        # The chatbot returns "refined_diagnosis", not "diagnosis" and "treatment"
        diagnosis_data = chatbot_result.get("refined_diagnosis", {})
        
        # ✅ CRITICAL FIX: Generate treatment separately since chatbot doesn't return it
        treatment_data = {}
        if diagnosis_data and unified_session.chatbot_session:
            try:
                from chatbot_pipeline import generate_treatment_after_final_diagnosis
                treatment_result = await generate_treatment_after_final_diagnosis(
                    unified_session.chatbot_session, 
                    {"refined_diagnosis": diagnosis_data}
                )
                treatment_data = treatment_result if treatment_result else {}
                print(f"✅ TREATMENT GENERATION: Successfully generated treatment data")
            except Exception as treatment_error:
                print(f"❌ TREATMENT GENERATION: Failed to generate treatment: {treatment_error}")
                # Continue without treatment data rather than failing completely
                treatment_data = {}
        
        # ✅ CRITICAL FIX: Handle Cannot Assess cases gracefully
        primary_condition_name = diagnosis_data.get("primary_diagnosis", {}).get("condition", "Unknown")
        primary_confidence = diagnosis_data.get("primary_diagnosis", {}).get("confidence", "Unknown")
        
        # ✅ Handle Cannot Assess cases
        if primary_condition_name == "Cannot Assess" or primary_confidence == "Cannot Assess":
            print(f"⚠️ CANNOT ASSESS: Primary diagnosis is Cannot Assess - {primary_condition_name}")
            # Build a proper Cannot Assess response
            final_diagnosis = {
                "primary_condition": {
                    "condition_name": primary_condition_name,
                    "confidence": 0.0,  # Zero confidence for Cannot Assess
                    "severity": "Cannot Assess",
                    "description": diagnosis_data.get("primary_diagnosis", {}).get("assessment_summary", "The image quality or content does not allow for proper dermatological assessment."),
                    "medical_reasoning": diagnosis_data.get("primary_diagnosis", {}).get("detailed_reasoning", "Assessment cannot be completed due to image quality or visibility issues."),
                    "supporting_evidence": ["Image quality insufficient for assessment"],
                    "differential_considerations": ["Proper image capture required for diagnosis"]
                },
                "secondary_conditions": [],
                "overall_confidence": 0.0,
                "diagnostic_summary": "Cannot provide assessment - image quality insufficient",
                "key_findings": ["Assessment not possible with current image"]
            }
        else:
            # Build normal diagnosis structure for valid assessments
            final_diagnosis = {
                "primary_condition": {
                    "condition_name": primary_condition_name,
                    "confidence": 0.85,  # High confidence after full analysis
                    "severity": "moderate",  # Could be parsed from diagnosis
                    "description": diagnosis_data.get("primary_diagnosis", {}).get("assessment_summary", ""),
                    "medical_reasoning": diagnosis_data.get("primary_diagnosis", {}).get("detailed_reasoning", ""),
                    "supporting_evidence": diagnosis_data.get("visual_key_features", []),
                    "differential_considerations": diagnosis_data.get("critical_review_of_initial_ai", {}).get("refined_differential_diagnoses", [])
                },
                "secondary_conditions": [],
                "overall_confidence": 0.85,
                "diagnostic_summary": diagnosis_data.get("final_clinical_notes", ""),
                "key_findings": diagnosis_data.get("visual_key_features", [])
            }
        
        # ✅ CRITICAL FIX: Build treatment plan structure (handle Cannot Assess)
        if primary_condition_name == "Cannot Assess" or primary_confidence == "Cannot Assess":
            # For Cannot Assess cases, provide guidance on getting better images/consultation
            treatment_plan = {
                "immediate_steps": [
                    "Retake photograph with better lighting and focus",
                    "Ensure the affected area is clearly visible",
                    "Consider consulting a dermatologist in person"
                ],
                "treatment_categories": [],
                "lifestyle_modifications": [],
                "when_to_see_doctor": [
                    "If symptoms worsen or persist",
                    "For proper in-person dermatological assessment",
                    "If you have concerns about the skin condition"
                ],
                "follow_up_schedule": "Schedule dermatologist consultation",
                "important_warnings": [
                    "This assessment could not be completed due to image quality",
                    "Professional in-person evaluation recommended"
                ]
            }
        else:
            # Build normal treatment plan for valid diagnoses
            treatment_plan = {
                "immediate_steps": [],
                "treatment_categories": [],
                "lifestyle_modifications": [],
                "when_to_see_doctor": [],
                "follow_up_schedule": "Follow up in 2-4 weeks",
                "important_warnings": []
            }
        
        if treatment_data:
            topical = treatment_data.get("topical_therapy", {})
            systemic = treatment_data.get("systemic_therapy", {})
            adjunctive = treatment_data.get("adjunctive_therapy", {})
            follow_up = treatment_data.get("follow_up_care", {})
            education = treatment_data.get("patient_education", {})
            
            if topical:
                treatment_plan["treatment_categories"].append({
                    "category": "topical",
                    "recommendations": [topical.get("first_line", ""), topical.get("second_line", "")],
                    "products": [],
                    "warnings": [],
                    "follow_up_timeline": topical.get("application_instructions", "")
                })
            
            if adjunctive:
                treatment_plan["lifestyle_modifications"] = [adjunctive.get("lifestyle_modifications", "")]
            
            if education:
                treatment_plan["important_warnings"] = education.get("warning_signs", [])
                treatment_plan["when_to_see_doctor"] = education.get("warning_signs", [])
        
        # Update pre-analysis session with final results
        if unified_session.pre_analysis_session:
            unified_session.pre_analysis_session.final_diagnosis = final_diagnosis
            unified_session.pre_analysis_session.treatment_plan = treatment_plan
            unified_session.pre_analysis_session.completed_at = datetime.now()
            unified_session.pre_analysis_session.current_stage = "complete"
        
        # Save to database if we have analysis_id from chatbot session
        analysis_id = getattr(unified_session.chatbot_session, 'analysis_id', None) if unified_session.chatbot_session else None
        if analysis_id:
            await update_analysis_with_treatment(analysis_id, treatment_data, db)
            
            # ✅ SESSION HISTORY: Complete session with final diagnosis and treatment
            try:
                from session_bridge import SessionBridge
                session_completed = SessionBridge.complete_session_with_results(
                    session_id, 
                    final_diagnosis, 
                    treatment_plan
                )
                if session_completed:
                    logging.info(f"✅ SESSION HISTORY - Completed session {session_id} with final results")
            except Exception as session_error:
                logging.error(f"❌ SESSION HISTORY - Error completing session: {session_error}")
                # Don't fail if session completion fails
        
        return FinalDiagnosisResponse(
            success=True,
            final_diagnosis=final_diagnosis,
            treatment_plan=treatment_plan,
            session_summary={
                "session_id": session_id,
                "total_duration": "N/A",
                "questions_answered": len(unified_session.pre_analysis_session.static_answers or []) + len(targeted_answers) if unified_session.pre_analysis_session else len(targeted_answers),
                "confidence_progression": f"{unified_session.pre_analysis_session.initial_diagnosis.confidence_level} → high" if unified_session.pre_analysis_session and unified_session.pre_analysis_session.initial_diagnosis else "unknown → high"
            },
            confidence_metrics={
                "initial_confidence": 0.6,
                "image_analysis_confidence": 0.75,
                "final_confidence": 0.85
            }
        )
        
    except Exception as e:
        logging.error(f"Error in generate_final_diagnosis: {e}")
        raise HTTPException(status_code=500, detail="Failed to generate final diagnosis")

# REMOVED: Duplicate /analyze endpoint - using the one at line 4644 with session creation fix


@router.get("/analysis-history", response_model=AnalysisHistoryResponse, summary="Get Analysis History", description="Retrieves past analysis results. Doctors and admins can see all results.")
async def get_analysis_history(
    user_id: Optional[str] = None, 
    limit: int = 10, 
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Fetches a list of previous skin analysis records from the database.
    - Admins and authorized doctors (can_access_all_analyses=True) can see ALL results
    - Regular doctors and users can only see their own results
    """
    try:
        # Query using the imported AnalysisResult ORM model
        query = db.query(AnalysisResult)
        
        # Apply filtering based on user role and permissions
        if (current_user.role == "super_admin" or 
            current_user.role == "admin" or 
            (current_user.role == "doctor" and current_user.can_access_all_analyses)):
            # Super admins, admins, and authorized doctors can see ALL results - no filtering
            print(f"Authorized {current_user.role} {current_user.email} fetching ALL analysis history")
        else:
            # Regular doctors, users can only see their own results
            print(f"{current_user.role} {current_user.email} fetching own analysis history only")
            query = query.filter(cast(AnalysisResult.user_id, Integer) == current_user.id)
        
        # If user_id is explicitly provided and user has permission, allow filtering
        if user_id and (current_user.role == "super_admin" or 
                       current_user.role == "admin" or 
                       (current_user.role == "doctor" and current_user.can_access_all_analyses)):
            print(f"Authorized {current_user.role} filtering by specific user: {user_id}")
            try:
                user_id_value = int(user_id) if user_id.isdigit() else user_id
                query = query.filter(AnalysisResult.user_id == user_id_value)
            except Exception as e:
                print(f"Error filtering by user_id: {str(e)}")
            
        results = query.order_by(AnalysisResult.created_at.desc()).limit(limit).all()
        print(f"Retrieved {len(results)} analysis history records for {current_user.role} {current_user.email}")
        
        # Format results for the API response
        result_list = []
        for analysis in results:
            try:
                # Access fields directly since we're storing structured data now, not JSON
                conditions = analysis.conditions or []
                
                result_dict = {
                    "id": analysis.id,
                    "user_id": str(analysis.user_id) if analysis.user_id is not None else "anonymous",
                    "created_at": analysis.created_at.isoformat() if analysis.created_at else "",
                    "summary": analysis.summary or "N/A",
                    "face_detected": analysis.face_detected or False,
                    "num_conditions": len(conditions) if isinstance(conditions, list) else 0,
                    "originalImage": analysis.original_image,
                }
                result_list.append(result_dict)
            except Exception as item_err:
                print(f"Error processing history item {analysis.id}: {str(item_err)}")
            
        return AnalysisHistoryResponse(success=True, data=result_list)
    except Exception as e:
        print(f"Error retrieving analysis history: {e}")
        import traceback
        traceback.print_exc()
        return AnalysisHistoryResponse(success=False, data=None, error=f"Failed to retrieve history: {str(e)}")

@router.post("/upload-image", response_model=ApiResponse, summary="Upload Image", description="Allows uploading an image file directly (alternative to base64).")
async def upload_image(file: UploadFile = File(...)):
    """Handles direct image file uploads, performs basic validation."""
    try:
        contents = await file.read()
        
        # Basic Validation (Example: Size Limit)
        MAX_SIZE = 10 * 1024 * 1024 # 10 MB limit
        if len(contents) > MAX_SIZE:
            raise HTTPException(status_code=413, detail=f"Image file size exceeds limit ({MAX_SIZE / 1024 / 1024}MB)")
            
        # Optional: Content Type Check
        # allowed_types = ["image/jpeg", "image/png"]
        # if file.content_type not in allowed_types:
        #     raise HTTPException(status_code=415, detail=f"Unsupported image type: {file.content_type}. Allowed: {allowed_types}")
            
        print(f"Image '{file.filename}' ({file.content_type}, {len(contents)} bytes) uploaded successfully.")
        # In a real scenario, might save the image and return a URL/ID, or process it
        return ApiResponse(
            success=True,
            data={
                "filename": file.filename,
                "contentType": file.content_type,
                "size": len(contents),
                "message": "Image uploaded successfully. Ready for analysis."
                # "image_id": some_generated_id # Example if saving
            }
        )
    except HTTPException as http_exc:
        # Re-raise validation errors
        raise http_exc
    except Exception as e:
        print(f"Error uploading image '{file.filename}': {e}")
        # Return consistent error format
        return JSONResponse(
            status_code=500,
            content=ApiResponse(success=False, error=f"Image upload failed: {str(e)}").model_dump()
        )

@router.get("/conditions", response_model=ApiResponse, summary="Get Mock Conditions", description="Returns the list of mock skin conditions known by the system.")
async def get_conditions():
    """Returns the static list of mock skin conditions (for frontend display, etc.)."""
    # Returns data imported from mock_data
    return ApiResponse(success=True, data=SKIN_CONDITIONS)

@router.get("/products", response_model=ApiResponse, summary="Get Mock Products", description="Returns the list of mock recommended products.")
async def get_products():
    """Returns the static list of mock product recommendations."""
    # Returns data imported from mock_data
    return ApiResponse(success=True, data=RECOMMENDED_PRODUCTS)

@router.post("/debug-log", summary="Debug Log Endpoint", description="Receives arbitrary JSON data from the client and logs it on the server.")
async def debug_log(data: Dict[str, Any]):
    """Simple endpoint to accept and print debug data from clients."""
    print("==== CLIENT DEBUG LOG ====")
    try:
        # Pretty-print the JSON data
        print(json.dumps(data, indent=2))
    except Exception as e:
        # Fallback if JSON serialization fails
        print(f"Error dumping debug data as JSON: {e}")
        print("Raw debug data:", data)
    print("========================")
    # Simple success response, no data payload needed
    return {"success": True}

@router.get("/analysis/{analysis_id}", response_model=ApiResponse, summary="Get Analysis Details", description="Retrieves a specific analysis by ID. Doctors and admins can access any analysis.")
async def get_analysis_by_id(
    analysis_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Fetches a specific analysis result from the database.
    - Admins and authorized doctors (can_access_all_analyses=True) can access ANY analysis
    - Regular doctors and users can only access their own analyses
    """
    try:
        # Query using the imported AnalysisResult ORM model
        analysis = db.query(AnalysisResult).filter(AnalysisResult.id == analysis_id).first()
        
        if not analysis:
            return ApiResponse(success=False, error=f"Analysis with ID {analysis_id} not found")
        
        # Check access permissions
        can_access_all = (current_user.role == "super_admin" or 
                         current_user.role == "admin" or 
                         (current_user.role == "doctor" and current_user.can_access_all_analyses))
        
        if not can_access_all:
            # Regular doctors and users can only access their own analyses
            if analysis.user_id != current_user.id:
                return ApiResponse(success=False, error="Access denied. You can only view your own analyses.")
        
        access_type = "authorized (all access)" if can_access_all else "own analysis only"
        print(f"{current_user.role} {current_user.email} accessing analysis {analysis_id} ({access_type})")
        
        if not analysis:
            return ApiResponse(success=False, error=f"Analysis with ID {analysis_id} not found")
        
        # Create a safe response with non-null values
        response_data = {
            "id": analysis.id,
            "user_id": str(analysis.user_id) if analysis.user_id else "anonymous",
            "created_at": analysis.created_at.isoformat() if analysis.created_at else None,
            "summary": analysis.summary or "No summary available",
            "face_detected": analysis.face_detected or False,
            "skin_type": analysis.skin_type,  # Ensure this is included
            "skin_tone": analysis.skin_tone,  # Ensure this is included
        }
        
        # Handle fields that might be stored as JSON
        for field in ['conditions', 'face_mesh_points', 'heatmap_data', 'recommended_products', 'medgemma_diagnosis', 'medgemma_treatment']:
            value = getattr(analysis, field, None)
            if value:
                if isinstance(value, str):
                    try:
                        response_data[field] = json.loads(value)
                    except:
                        response_data[field] = None
                else:
                    response_data[field] = value
            else:
                response_data[field] = None
        
        # Include image data (using camelCase for frontend compatibility)
        response_data["originalImage"] = analysis.original_image
        response_data["processedImage"] = analysis.processed_image
        
        # For debugging
        print(f"ANALYSIS DEBUG - Returning fields: {list(response_data.keys())}")
        print(f"ANALYSIS DEBUG - Has skin_type: {response_data['skin_type'] is not None}")
        print(f"ANALYSIS DEBUG - Has skin_tone: {response_data['skin_tone'] is not None}")
        print(f"ANALYSIS DEBUG - Has conditions: {response_data['conditions'] is not None}")
        
        return ApiResponse(success=True, data=response_data)
        
    except Exception as e:
        print(f"Error retrieving analysis {analysis_id}: {e}")
        import traceback
        traceback.print_exc()
        return ApiResponse(success=False, error=f"Failed to retrieve analysis: {str(e)}")

# ==================== CHATBOT ENDPOINTS ====================

# Chatbot start endpoint removed - questions are now generated directly in the main analysis pipeline

@router.post("/chatbot/continue", response_model=ApiResponse, summary="Continue Chatbot Conversation", description="Continues the interactive Q&A session with user responses.")
async def continue_chatbot_conversation(
    request: Dict[str, Any],
    db: Session = Depends(get_db)
):
    """
    Continues an interactive diagnostic conversation with user responses.
    Either generates more questions or provides refined diagnosis.
    """
    try:
        logging.info(f"🤖 CHATBOT CONTINUE - Received request: {request}")
        
        session_id = request.get("session_id")
        responses = request.get("responses", [])
        
        logging.info(f"🤖 CHATBOT CONTINUE - Session ID: {session_id}")
        logging.info(f"🤖 CHATBOT CONTINUE - Responses: {responses}")
        
        if not session_id:
            logging.error("❌ CHATBOT CONTINUE - No session ID provided")
            raise HTTPException(status_code=400, detail="Session ID is required")
        
        if not responses:
            logging.error("❌ CHATBOT CONTINUE - No responses provided")
            raise HTTPException(status_code=400, detail="User responses are required")
        
        # Check if session exists
        # Already imported at top of file
        session = get_chatbot_session(session_id)
        if not session:
            logging.error(f"❌ CHATBOT CONTINUE - Session {session_id} not found")
            raise HTTPException(status_code=404, detail=f"Session {session_id} not found or expired")
        
        logging.info(f"✅ CHATBOT CONTINUE - Session {session_id} found, proceeding with conversation")
        
        # --- CRITICAL FIX for 'White Square' bug ---
        # The session from cache has a placeholder image. We must retrieve the original.
        from models import AnalysisResult
        import base64
        from PIL import Image
        import io

        # Use the analysis_id from the session to find the original analysis record
        analysis_record = db.query(AnalysisResult).filter(AnalysisResult.id == session.analysis_id).first()
        if not analysis_record or not analysis_record.original_image:
            logging.error(f"❌ CHATBOT CONTINUE - Original analysis image not found for analysis_id: {session.analysis_id}")
            raise HTTPException(status_code=404, detail="Original analysis image not found for this session.")
        
        # Decode the base64 image from the database and create a PIL Image object
        image_bytes = base64.b64decode(analysis_record.original_image)
        original_image = Image.open(io.BytesIO(image_bytes))
        # --- END FIX ---
        
        # Continue conversation with the unified conversation handler, now passing the real image
        conversation_result = await continue_conversation_progressive(session_id, responses, original_image)
        
        logging.info(f"🤖 CHATBOT CONTINUE - Conversation result: {conversation_result}")
        
        if not conversation_result.get("success", False):
            error_msg = conversation_result.get("error", "Failed to continue conversation")
            logging.error(f"❌ CHATBOT CONTINUE - Conversation failed: {error_msg}")
            raise HTTPException(status_code=500, detail=error_msg)
        
        logging.info(f"✅ CHATBOT CONTINUE - Conversation continued for session {session_id}")
        
        # If conversation is complete, we now return diagnosis immediately and generate treatment separately
        if conversation_result.get("conversation_complete", False):
            refined_diagnosis = conversation_result.get("refined_diagnosis", {})
            
            logging.info(f"🎯 CHATBOT CONTINUE - Conversation complete with refined diagnosis: {refined_diagnosis}")
            
            # Update the AnalysisResult in the database with diagnosis only
            from models import AnalysisResult
            from sqlalchemy.orm import Session
            
            # Ensure db session is available
            if not isinstance(db, Session):
                logging.error("❌ CHATBOT CONTINUE - Database session not provided correctly for update.")
                raise HTTPException(status_code=500, detail="Internal server error: Database session missing.")

            analysis = db.query(AnalysisResult).filter(AnalysisResult.id == session.analysis_id).first()
            if analysis:
                logging.info(f"Updating analysis {session.analysis_id} with refined diagnosis.")
                try:
                    # Update with refined diagnosis
                    analysis.medgemma_diagnosis = refined_diagnosis
                    db.commit()
                    logging.info(f"Analysis {session.analysis_id} updated with refined diagnosis")
                except Exception as db_error:
                    logging.error(f"Failed to update analysis {session.analysis_id}: {db_error}")
                    db.rollback()
            else:
                logging.warning(f"Analysis {session.analysis_id} not found for diagnosis update")
            
            # Return success with refined diagnosis and flag for progressive treatment
            return ApiResponse(
                success=True,
                message="Conversation completed successfully. Diagnosis generated. Treatment will be available via streaming endpoint.",
                data={
                    "session_id": session_id,
                    "conversation_complete": True,
                    "refined_diagnosis": refined_diagnosis,
                    "conversation_history": session.conversation_history,
                    "treatment_streaming_available": True  # Flag for frontend
                }
            )
        else:
            # Continue with more questions
            return ApiResponse(
                success=True,
                message="Conversation continued with more questions",
                data=conversation_result
            )
    
    except HTTPException as http_exc:
        logging.error(f"❌ CHATBOT CONTINUE - HTTP Exception: {http_exc.detail}")
        raise http_exc
    except Exception as e:
        logging.exception(f"❌ CHATBOT CONTINUE - Unexpected error: {e}")
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")

@router.post("/chatbot/stream-treatment", response_model=ApiResponse, summary="Stream Treatment After Diagnosis", description="Generates treatment recommendations progressively after diagnosis is complete.")
async def stream_treatment_recommendations(
    request: Dict[str, Any],
    db: Session = Depends(get_db)
):
    """
    Generates treatment recommendations progressively after diagnosis is complete.
    This prevents 524 timeouts by separating diagnosis and treatment generation.
    """
    try:
        logging.info(f"🧬 TREATMENT STREAM - Received request: {request}")
        
        session_id = request.get("session_id")
        
        if not session_id:
            logging.error("❌ TREATMENT STREAM - No session ID provided")
            raise HTTPException(status_code=400, detail="Session ID is required")
        
        # Get the session
        # Already imported at top of file
        session = get_chatbot_session(session_id)
        if not session:
            logging.error(f"❌ TREATMENT STREAM - Session {session_id} not found")
            raise HTTPException(status_code=404, detail=f"Session {session_id} not found or expired")
        
        # Check if refined diagnosis exists
        if not session.refined_diagnosis:
            logging.error(f"❌ TREATMENT STREAM - No refined diagnosis found for session {session_id}")
            raise HTTPException(status_code=400, detail="Refined diagnosis not available. Complete diagnosis first.")
        
        logging.info(f"✅ TREATMENT STREAM - Generating treatment for session {session_id}")
        
        # Generate treatment recommendations
        from chatbot_pipeline import generate_treatment_after_final_diagnosis
        treatment_result = await generate_treatment_after_final_diagnosis(session, session.refined_diagnosis)
        
        if treatment_result and 'error' not in treatment_result:
            logging.info("✅ TREATMENT STREAM - Treatment recommendations generated successfully")
            
            # Store treatment in session
            session.treatment_recommendations = treatment_result
            session.conversation_history.append({
                "type": "treatment_recommendations",
                "content": treatment_result,
                "timestamp": datetime.now().isoformat()
            })
            
            # Update the AnalysisResult in the database with treatment
            from models import AnalysisResult
            
            analysis = db.query(AnalysisResult).filter(AnalysisResult.id == session.analysis_id).first()
            if analysis:
                logging.info(f"Updating analysis {session.analysis_id} with treatment recommendations.")
                try:
                    analysis.medgemma_treatment = treatment_result
                    db.commit()
                    logging.info(f"Analysis {session.analysis_id} updated with treatment recommendations")
                except Exception as db_error:
                    logging.error(f"Failed to update analysis {session.analysis_id} with treatment: {db_error}")
                    db.rollback()
            else:
                logging.warning(f"Analysis {session.analysis_id} not found for treatment update")
            
            # ✅ FIXED: Clean up session from memory after treatment is complete
            from chatbot_session_manager import remove_session_from_memory
            remove_session_from_memory(session_id)
            logging.info(f"✅ SESSION CLEANUP: Removed session {session_id} from memory after treatment completion")
            
            return ApiResponse(
                success=True,
                message="Treatment recommendations generated successfully",
                data={
                    "session_id": session_id,
                    "treatment_recommendations": treatment_result,
                    "conversation_complete": True
                }
            )
        else:
            treatment_error = treatment_result.get("error", "Unknown error") if treatment_result else "No response"
            logging.error(f"❌ TREATMENT STREAM - Treatment generation failed: {treatment_error}")
            
            return ApiResponse(
                success=False,
                message=f"Treatment generation failed: {treatment_error}",
                data={
                    "session_id": session_id,
                    "treatment_error": treatment_error
                }
            )
    
    except HTTPException as http_exc:
        logging.error(f"❌ TREATMENT STREAM - HTTP Exception: {http_exc.detail}")
        raise http_exc
    except Exception as e:
        logging.exception(f"❌ TREATMENT STREAM - Unexpected error: {e}")
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")

@router.post("/analysis/{analysis_id}/treatment", response_model=ApiResponse, summary="Save Treatment Recommendations", description="Saves treatment recommendations to an existing analysis result.")
async def save_treatment_to_analysis(
    analysis_id: int,
    treatment_data: Dict[str, Any],
    db: Session = Depends(get_db)
):
    """
    Saves treatment recommendations to an existing analysis result.
    This is called after the chatbot conversation is complete and final diagnosis is determined.
    """
    try:
        logging.info(f"Saving treatment recommendations to analysis {analysis_id}")
        
        # Validate that the analysis exists
        analysis = db.query(AnalysisResult).filter(AnalysisResult.id == analysis_id).first()
        if not analysis:
            raise HTTPException(status_code=404, detail=f"Analysis {analysis_id} not found")
        
        # Extract treatment data from the request
        treatment_recommendations = treatment_data.get("treatment_recommendations", {})
        
        if not treatment_recommendations:
            raise HTTPException(status_code=400, detail="No treatment recommendations provided")
        
        # Update the analysis with treatment data
        success = await update_analysis_with_treatment(analysis_id, treatment_recommendations, db)
        
        if success:
            logging.info(f"Successfully saved treatment recommendations to analysis {analysis_id}")
            return ApiResponse(
                success=True,
                message=f"Treatment recommendations saved to analysis {analysis_id}",
                data={"analysis_id": analysis_id, "treatment_saved": True}
            )
        else:
            raise HTTPException(status_code=500, detail="Failed to save treatment recommendations")
            
    except HTTPException as http_exc:
        raise http_exc
    except Exception as e:
        logging.exception(f"Error saving treatment to analysis {analysis_id}: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to save treatment: {str(e)}")

@router.get("/chatbot/session/{session_id}", response_model=ApiResponse, summary="Get Chatbot Session", description="Retrieves the current state of a chatbot session.")
async def get_chatbot_session_info(session_id: str):
    """
    Retrieves information about an active chatbot session.
    """
    try:
        session = get_chatbot_session(session_id)
        
        if not session:
            raise HTTPException(status_code=404, detail="Session not found or expired")
        
        session_data = {
                "session_id": session.session_id,
                "created_at": session.created_at.isoformat(),
                "is_complete": session.is_complete,
                "initial_diagnosis": session.initial_diagnosis,
                "current_questions": session.current_questions,
                "conversation_history": session.conversation_history,
                "refined_diagnosis": session.refined_diagnosis
            }
        
        # Add treatment recommendations if available
        if hasattr(session, 'treatment_recommendations') and session.treatment_recommendations:
            session_data["treatment_recommendations"] = session.treatment_recommendations
        
        return ApiResponse(
            success=True,
            data=session_data
        )
        
    except HTTPException as http_exc:
        raise http_exc
    except Exception as e:
        logging.exception(f"Error retrieving chatbot session: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to retrieve session: {str(e)}")


# === ANALYSIS SESSION HISTORY ENDPOINTS ===

@router.get("/analysis/{analysis_id}/session-history", response_model=ApiResponse, summary="Get Analysis Session History", description="Get complete session history for an analysis (Doctor/Admin only)")
async def get_analysis_session_history(
    analysis_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_doctor_or_admin())
):
    """
    Get complete session history for a specific analysis.
    Shows the full patient journey: static questions → AI questions → diagnosis → treatment.
    """
    try:
        from session_storage_service import SessionStorageService
        
        # Verify analysis exists and user has access
        analysis = db.query(AnalysisResult).filter(AnalysisResult.id == analysis_id).first()
        if not analysis:
            raise HTTPException(status_code=404, detail="Analysis not found")
        
        # Check if doctor has permission to access this analysis
        has_all_access = can_doctor_access_all_analyses(current_user)
        if not has_all_access and analysis.user_id != current_user.id:
            raise HTTPException(status_code=403, detail="Access denied to this analysis")
        
        # Get session history
        storage = SessionStorageService(db)
        session_history = storage.get_session_history(analysis_id, current_user.id)
        
        if not session_history:
            return ApiResponse(
                success=True,
                message="No session history found for this analysis",
                data={"has_session_history": False}
            )
        
        # Include basic analysis info
        session_history["analysis_info"] = {
            "id": analysis.id,
            "created_at": analysis.created_at.isoformat(),
            "summary": analysis.summary,
            "face_detected": analysis.face_detected,
            "patient_id": analysis.patient_id
        }
        
        logging.info(f"Doctor {current_user.email} accessed session history for analysis {analysis_id}")
        
        return ApiResponse(
            success=True,
            message="Session history retrieved successfully",
            data=session_history
        )
        
    except HTTPException as e:
        raise e
    except Exception as e:
        logging.error(f"Error retrieving session history for analysis {analysis_id}: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to retrieve session history: {str(e)}")

@router.get("/patient/{patient_id}/session-summaries", response_model=ApiResponse, summary="Get Patient Session Summaries", description="Get all session summaries for a patient (Doctor/Admin only)")
async def get_patient_session_summaries(
    patient_id: int,
    limit: int = 20,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_doctor_or_admin())
):
    """
    Get session summaries for all analyses of a specific patient.
    Provides overview of patient's analysis history.
    """
    try:
        from session_storage_service import SessionStorageService
        from patient_models import Patient, DoctorPatientRelationship
        
        # Verify patient exists and doctor has access
        patient = db.query(Patient).filter(Patient.id == patient_id).first()
        if not patient:
            raise HTTPException(status_code=404, detail="Patient not found")
        
        # Check doctor-patient relationship (unless admin with all access)
        has_all_access = can_doctor_access_all_analyses(current_user)
        if not has_all_access:
            relationship = db.query(DoctorPatientRelationship).filter(
                DoctorPatientRelationship.doctor_id == current_user.id,
                DoctorPatientRelationship.patient_id == patient_id,
                DoctorPatientRelationship.is_active == True
            ).first()
            
            if not relationship:
                raise HTTPException(status_code=403, detail="Access denied to this patient")
        
        # Get session summaries
        storage = SessionStorageService(db)
        summaries = storage.get_patient_session_summaries(patient_id, limit)
        
        logging.info(f"Doctor {current_user.email} accessed session summaries for patient {patient_id}")
        
        return ApiResponse(
            success=True,
            message=f"Retrieved {len(summaries)} session summaries",
            data={
                "patient_id": patient_id,
                "patient_name": f"{patient.first_name} {patient.last_name}",
                "summaries": summaries,
                "total_sessions": len(summaries)
            }
        )
        
    except HTTPException as e:
        raise e
    except Exception as e:
        logging.error(f"Error retrieving session summaries for patient {patient_id}: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to retrieve session summaries: {str(e)}")

@router.get("/doctor/recent-sessions", response_model=ApiResponse, summary="Get Doctor's Recent Sessions", description="Get recent session summaries for doctor's patients (Doctor/Admin only)")
async def get_doctor_recent_sessions(
    limit: int = 50,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_doctor_or_admin())
):
    """
    Get recent session summaries for all of doctor's patients.
    Useful for doctor dashboard overview.
    """
    try:
        from session_storage_service import SessionStorageService
        from patient_models import Patient, DoctorPatientRelationship
        
        # Check if doctor has permission to access all analyses
        has_all_access = can_doctor_access_all_analyses(current_user)
        
        # Build query for analyses
        if has_all_access:
            # Admin/authorized doctors can see all
            analyses_query = db.query(AnalysisResult).join(
                AnalysisSession, AnalysisResult.id == AnalysisSession.analysis_id
            ).order_by(desc(AnalysisResult.created_at)).limit(limit)
        else:
            # Regular doctors only see their patients
            analyses_query = db.query(AnalysisResult).join(
                Patient, AnalysisResult.patient_id == Patient.id
            ).join(
                DoctorPatientRelationship, Patient.id == DoctorPatientRelationship.patient_id
            ).join(
                AnalysisSession, AnalysisResult.id == AnalysisSession.analysis_id
            ).filter(
                DoctorPatientRelationship.doctor_id == current_user.id,
                DoctorPatientRelationship.is_active == True
            ).order_by(desc(AnalysisResult.created_at)).limit(limit)
        
        analyses = analyses_query.all()
        
        # Build session summaries
        recent_sessions = []
        for analysis in analyses:
            session = db.query(AnalysisSession).filter(
                AnalysisSession.analysis_id == analysis.id
            ).first()
            
            if session:
                patient = db.query(Patient).filter(Patient.id == analysis.patient_id).first()
                
                recent_sessions.append({
                    "analysis_id": analysis.id,
                    "session_id": session.session_id,
                    "created_at": analysis.created_at.isoformat(),
                    "completed_at": session.completed_at.isoformat() if session.completed_at else None,
                    "completion_status": session.completion_status,
                    "total_questions_asked": session.total_questions_asked,
                    "session_duration_seconds": session.session_duration_seconds,
                    "patient_name": f"{patient.first_name} {patient.last_name}" if patient else "Unknown",
                    "patient_id": analysis.patient_id,
                    "summary": analysis.summary[:200] + "..." if len(analysis.summary) > 200 else analysis.summary
                })
        
        logging.info(f"Doctor {current_user.email} accessed {len(recent_sessions)} recent sessions")
        
        return ApiResponse(
            success=True,
            message=f"Retrieved {len(recent_sessions)} recent sessions",
            data={
                "sessions": recent_sessions,
                "total_sessions": len(recent_sessions),
                "access_level": "all" if has_all_access else "own_patients"
            }
        )
        
    except Exception as e:
        logging.error(f"Error retrieving recent sessions for doctor {current_user.id}: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to retrieve recent sessions: {str(e)}")


@router.get("/system-metrics", response_model=ApiResponse)
async def get_system_metrics():
    """Get real-time system performance metrics."""
    try:
        import psutil
        import time
        from datetime import datetime
        
        # Get system metrics
        cpu_percent = psutil.cpu_percent(interval=0.1)
        memory = psutil.virtual_memory()
        
        # Get GPU info if available
        gpu_info = "N/A"
        gpu_memory = "N/A"
        try:
            import torch
            if torch.cuda.is_available():
                gpu_memory_used = torch.cuda.memory_allocated(0) / 1e9
                gpu_memory_total = torch.cuda.get_device_properties(0).total_memory / 1e9
                gpu_info = f"{gpu_memory_used:.1f}GB / {gpu_memory_total:.1f}GB"
                gpu_memory = f"{(gpu_memory_used/gpu_memory_total)*100:.1f}%"
        except:
            pass
        
        # Get MedGemma performance stats
        medgemma_stats = "Not Available"
        avg_inference_time = "N/A"
        total_inferences = 0
        
        try:
            from medgemma_pipeline import inference_times, medgemma_pipe
            if inference_times:
                avg_inference_time = f"{sum(inference_times)/len(inference_times):.1f}s"
                total_inferences = len(inference_times)
                recent_avg = sum(inference_times[-10:]) / min(10, len(inference_times))
                medgemma_stats = f"Avg: {avg_inference_time}, Recent: {recent_avg:.1f}s"
            
            # Check if MedGemma is loaded
            model_status = "Loaded" if medgemma_pipe is not None else "Not Loaded"
        except:
            model_status = "Unknown"
        
        # Get worker count
        worker_count = "N/A"
        try:
            from medgemma_pipeline import MAX_WORKERS
            worker_count = str(MAX_WORKERS)
        except:
            pass
        
        metrics = {
            "system_health": {
                "cpu_usage": f"{cpu_percent:.1f}%",
                "memory_usage": f"{memory.percent:.1f}%",
                "gpu_memory": gpu_memory,
                "uptime": datetime.now().strftime("%H:%M:%S")
            },
            "ai_performance": {
                "model_status": model_status,
                "avg_inference_time": avg_inference_time,
                "total_analyses": total_inferences,
                "worker_threads": worker_count
            },
            "real_time_stats": {
                "analyses_today": total_inferences,  # Could be enhanced with daily tracking
                "system_load": f"{cpu_percent:.0f}%",
                "response_time": avg_inference_time,
                "availability": "Online" if medgemma_pipe is not None else "Limited"
            }
        }
        
        return ApiResponse(
            success=True,
            message="System metrics retrieved successfully",
            data=metrics
        )
        
    except Exception as e:
        logging.error(f"Error getting system metrics: {e}")
        return ApiResponse(
            success=False,
            message=f"Failed to get system metrics: {str(e)}",
            data={}
        )

@router.get("/super-admin/memory-status", response_model=ApiResponse, summary="Get Memory Status", description="Get detailed GPU and system memory status (Super Admin only)")
async def get_memory_status(
    current_user: User = Depends(require_super_admin())
):
    """Get comprehensive memory status for monitoring and optimization."""
    try:
        # Import memory management functions
        from medgemma_pipeline import get_memory_status, get_memory_stats, medgemma_pipe
        
        # Get detailed memory statistics
        memory_stats = get_memory_stats()
        
        # Add model status
        memory_stats['model_loaded'] = medgemma_pipe is not None
        memory_stats['timestamp'] = datetime.now().isoformat()
        
        # Calculate memory efficiency metrics
        if 'gpu_allocated_gb' in memory_stats and 'gpu_max_allocated_gb' in memory_stats:
            if memory_stats['gpu_max_allocated_gb'] > 0:
                memory_stats['gpu_efficiency'] = f"{(memory_stats['gpu_allocated_gb'] / memory_stats['gpu_max_allocated_gb'] * 100):.1f}%"
            else:
                memory_stats['gpu_efficiency'] = "N/A"
        
        # Add memory pressure indicators
        memory_pressure = []
        if memory_stats.get('gpu_allocated_gb', 0) > 8:  # More than 8GB GPU usage
            memory_pressure.append("High GPU Memory Usage")
        if memory_stats.get('system_memory_percent', 0) > 85:  # More than 85% system memory
            memory_pressure.append("High System Memory Usage")
        if memory_stats.get('cpu_percent', 0) > 80:  # More than 80% CPU
            memory_pressure.append("High CPU Usage")
        
        memory_stats['memory_pressure'] = memory_pressure if memory_pressure else ["Normal"]
        memory_stats['status'] = "Critical" if len(memory_pressure) > 1 else "Warning" if memory_pressure else "Healthy"
        
        return ApiResponse(
            success=True,
            message="Memory status retrieved successfully",
            data=memory_stats
        )
        
    except Exception as e:
        logging.error(f"Error getting memory status: {e}")
        return ApiResponse(
            success=False,
            message=f"Failed to get memory status: {str(e)}",
            data={
                "error": str(e),
                "status": "Error",
                "timestamp": datetime.now().isoformat()
            }
        )

# === Admin Endpoints for Doctor Management ===

@router.post("/admin/doctors", response_model=ApiResponse, summary="Create Doctor", description="Create a new doctor account (Admin only)")
async def create_doctor(
    doctor_data: CreateDoctorRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin())
):
    """
    Create a new doctor account. Only accessible by admin users.
    """
    try:
        logging.info(f"Admin {current_user.email} creating new doctor: {doctor_data.email}")
        
        # Check if email already exists
        existing_user = db.query(User).filter(User.email == doctor_data.email).first()
        if existing_user:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email already registered"
            )
        
        # Check if license number already exists (if provided)
        if doctor_data.license_number:
            existing_license = db.query(User).filter(User.license_number == doctor_data.license_number).first()
            if existing_license:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="License number already registered"
                )
        
        # Create new doctor user
        new_doctor = User(
            email=doctor_data.email,
            role="doctor",
            first_name=doctor_data.first_name,
            last_name=doctor_data.last_name,
            specialization=doctor_data.specialization,
            license_number=doctor_data.license_number,
            phone=doctor_data.phone,
            is_active=doctor_data.is_active
        )
        
        db.add(new_doctor)
        db.commit()
        db.refresh(new_doctor)
        
        logging.info(f"Successfully created doctor account: {new_doctor.email} (ID: {new_doctor.id})")
        
        # Convert to response format
        doctor_response = DoctorResponse(
            id=new_doctor.id,
            email=new_doctor.email,
            first_name=new_doctor.first_name,
            last_name=new_doctor.last_name,
            specialization=new_doctor.specialization,
            license_number=new_doctor.license_number,
            phone=new_doctor.phone,
            role=new_doctor.role,
            is_active=new_doctor.is_active,
            created_at=new_doctor.created_at.isoformat(),
            updated_at=new_doctor.updated_at.isoformat() if new_doctor.updated_at else None,
            last_login=new_doctor.last_login.isoformat() if new_doctor.last_login else None
        )
        
        return ApiResponse(
            success=True,
            message="Doctor created successfully",
            data=doctor_response
        )
        
    except HTTPException as http_exc:
        raise http_exc
    except Exception as e:
        logging.exception(f"Error creating doctor: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create doctor: {str(e)}"
        )

@router.get("/admin/doctors", response_model=DoctorListResponse, summary="List Doctors", description="Get list of all doctors (Admin only)")
async def list_doctors(
    skip: int = 0,
    limit: int = 100,
    search: Optional[str] = None,
    active_only: bool = False,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin())
):
    """
    Get a list of all doctors with Redis caching. Only accessible by admin users.
    """
    try:
        logging.info(f"Admin {current_user.email} requesting doctors list")
        
        # Try to get from cache first
        cache_filters = {
            "skip": skip,
            "limit": limit,
            "search": search,
            "active_only": active_only
        }
        cached_doctors = cache_service.get_admin_doctors_list(**cache_filters)
        if cached_doctors and isinstance(cached_doctors, dict) and "doctors" in cached_doctors:
            logging.info(f"📦 Cache HIT: Admin doctors list")
            # Ensure cached data is properly formatted
            try:
                # Convert cached dict data back to DoctorResponse objects
                cached_doctor_responses = [DoctorResponse(**doctor_dict) for doctor_dict in cached_doctors["doctors"]]
                return DoctorListResponse(
                    success=True,
                    data=cached_doctor_responses,
                    total_count=cached_doctors["total_count"]
                )
            except Exception as cache_error:
                logging.warning(f"Cached data validation failed: {cache_error}. Clearing cache and fetching fresh data.")
                # Clear invalid cache
                cache_service.invalidate_admin_cache()
        
        # Build query
        query = db.query(User).filter(User.role == "doctor")
        
        # Apply filters
        if active_only:
            query = query.filter(User.is_active == True)
        
        if search:
            search_pattern = f"%{search}%"
            query = query.filter(
                (User.first_name.ilike(search_pattern)) |
                (User.last_name.ilike(search_pattern)) |
                (User.email.ilike(search_pattern)) |
                (User.specialization.ilike(search_pattern))
            )
        
        # Get total count
        total_count = query.count()
        
        # Apply pagination
        doctors = query.offset(skip).limit(limit).all()
        
        # Convert to response format
        doctor_responses = []
        for doctor in doctors:
            doctor_response = DoctorResponse(
                id=doctor.id,
                email=doctor.email,
                first_name=doctor.first_name,
                last_name=doctor.last_name,
                specialization=doctor.specialization,
                license_number=doctor.license_number,
                phone=doctor.phone,
                role=doctor.role,
                is_active=doctor.is_active,
                created_at=doctor.created_at.isoformat(),
                updated_at=doctor.updated_at.isoformat() if doctor.updated_at else None,
                last_login=doctor.last_login.isoformat() if doctor.last_login else None
            )
            doctor_responses.append(doctor_response)
        
        # Convert to serializable format for caching
        doctors_data = {
            "doctors": [doctor.model_dump() for doctor in doctor_responses],
            "total_count": total_count
        }
        
        # Cache for 5 minutes
        cache_service.set_admin_doctors_list(doctors_data, ttl=300, **cache_filters)
        logging.info(f"💾 Cache SET: Admin doctors list")
        
        logging.info(f"Returning {len(doctor_responses)} doctors out of {total_count} total")
        
        return DoctorListResponse(
            success=True,
            data=doctor_responses,
            total_count=total_count
        )
        
    except HTTPException as http_exc:
        raise http_exc
    except Exception as e:
        logging.exception(f"Error listing doctors: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list doctors: {str(e)}"
        )

@router.get("/admin/doctors/{doctor_id}", response_model=DoctorDetailResponse, summary="Get Doctor Details", description="Get details of a specific doctor (Admin only)")
async def get_doctor_details(
    doctor_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin())
):
    """
    Get details of a specific doctor. Only accessible by admin users.
    """
    try:
        logging.info(f"Admin {current_user.email} requesting details for doctor ID: {doctor_id}")
        
        doctor = db.query(User).filter(User.id == doctor_id, User.role == "doctor").first()
        
        if not doctor:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Doctor not found"
            )
        
        doctor_response = DoctorResponse(
            id=doctor.id,
            email=doctor.email,
            first_name=doctor.first_name,
            last_name=doctor.last_name,
            specialization=doctor.specialization,
            license_number=doctor.license_number,
            phone=doctor.phone,
            role=doctor.role,
            is_active=doctor.is_active,
            created_at=doctor.created_at.isoformat(),
            updated_at=doctor.updated_at.isoformat() if doctor.updated_at else None,
            last_login=doctor.last_login.isoformat() if doctor.last_login else None
        )
        
        return DoctorDetailResponse(
            success=True,
            data=doctor_response
        )
        
    except HTTPException as http_exc:
        raise http_exc
    except Exception as e:
        logging.exception(f"Error getting doctor details: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get doctor details: {str(e)}"
        )

@router.put("/admin/doctors/{doctor_id}", response_model=DoctorDetailResponse, summary="Update Doctor", description="Update doctor information (Admin only)")
async def update_doctor(
    doctor_id: int,
    doctor_data: UpdateDoctorRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin())
):
    """
    Update doctor information. Only accessible by admin users.
    """
    try:
        logging.info(f"Admin {current_user.email} updating doctor ID: {doctor_id}")
        
        doctor = db.query(User).filter(User.id == doctor_id, User.role == "doctor").first()
        
        if not doctor:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Doctor not found"
            )
        
        # Check for email conflicts if email is being updated
        if doctor_data.email and doctor_data.email != doctor.email:
            existing_user = db.query(User).filter(User.email == doctor_data.email).first()
            if existing_user:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Email already registered"
                )
        
        # Check for license number conflicts if license is being updated
        if doctor_data.license_number and doctor_data.license_number != doctor.license_number:
            existing_license = db.query(User).filter(User.license_number == doctor_data.license_number).first()
            if existing_license:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="License number already registered"
                )
        
        # Update fields that are provided
        update_data = doctor_data.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            if hasattr(doctor, field):
                setattr(doctor, field, value)
        
        db.commit()
        db.refresh(doctor)
        
        logging.info(f"Successfully updated doctor: {doctor.email} (ID: {doctor.id})")
        
        doctor_response = DoctorResponse(
            id=doctor.id,
            email=doctor.email,
            first_name=doctor.first_name,
            last_name=doctor.last_name,
            specialization=doctor.specialization,
            license_number=doctor.license_number,
            phone=doctor.phone,
            role=doctor.role,
            is_active=doctor.is_active,
            created_at=doctor.created_at.isoformat(),
            updated_at=doctor.updated_at.isoformat() if doctor.updated_at else None,
            last_login=doctor.last_login.isoformat() if doctor.last_login else None
        )
        
        return DoctorDetailResponse(
            success=True,
            data=doctor_response
        )
        
    except HTTPException as http_exc:
        raise http_exc
    except Exception as e:
        logging.exception(f"Error updating doctor: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update doctor: {str(e)}"
        )

@router.delete("/admin/doctors/{doctor_id}", response_model=ApiResponse, summary="Delete Doctor", description="Delete a doctor account (Admin only)")
async def delete_doctor(
    doctor_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin())
):
    """
    Delete a doctor account. Only accessible by admin users.
    Note: This is a soft delete - the account is marked as inactive.
    """
    try:
        logging.info(f"Admin {current_user.email} deleting doctor ID: {doctor_id}")
        
        doctor = db.query(User).filter(User.id == doctor_id, User.role == "doctor").first()
        
        if not doctor:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Doctor not found"
            )
        
        # Soft delete - mark as inactive instead of actually deleting
        doctor.is_active = False
        db.commit()
        
        logging.info(f"Successfully deactivated doctor: {doctor.email} (ID: {doctor.id})")
        
        return ApiResponse(
            success=True,
            message=f"Doctor {doctor.email} has been deactivated",
            data={"doctor_id": doctor_id, "deactivated": True}
        )
        
    except HTTPException as http_exc:
        raise http_exc
    except Exception as e:
        logging.exception(f"Error deleting doctor: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to delete doctor: {str(e)}"
        )

# === Doctor Endpoints for Patient Analysis Access ===

def can_doctor_access_all_analyses(current_user: User) -> bool:
    """Helper function to check if a doctor can access all analyses"""
    return (current_user.role == "super_admin" or 
            current_user.role == "admin" or 
            (current_user.role == "doctor" and current_user.can_access_all_analyses))

@router.get("/doctor/patients", response_model=AnalysisHistoryResponse, summary="Get All Patient Analyses", description="Get all patient analyses for doctors (Doctor/Admin only)")
async def get_all_patient_analyses(
    skip: int = 0,
    limit: int = 100,
    search: Optional[str] = None,
    date_filter: Optional[str] = None,
    condition_filter: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_doctor_or_admin())
):
    """
    Get patient analyses for doctors to review.
    - Admins and authorized doctors (can_access_all_analyses=True) can see ALL analyses
    - Regular doctors can only see their own analyses
    """
    try:
        # Check if doctor has permission to access all analyses
        has_all_access = can_doctor_access_all_analyses(current_user)
        access_type = "ALL analyses" if has_all_access else "own analyses only"
        logging.info(f"Doctor {current_user.email} requesting patient analyses ({access_type})")
        
        # Build query - apply permission filtering
        query = db.query(AnalysisResult)
        
        # Apply access control
        if not has_all_access:
            # Regular doctors can only see their own analyses
            query = query.filter(cast(AnalysisResult.user_id, Integer) == current_user.id)
        
        # Apply search filter
        if search:
            search_pattern = f"%{search}%"
            query = query.filter(
                (AnalysisResult.summary.ilike(search_pattern)) |
                (AnalysisResult.user_id.ilike(search_pattern))
            )
        
        # Apply date filter
        if date_filter and date_filter != 'all':
            from datetime import datetime, timedelta
            now = datetime.utcnow()
            
            if date_filter == 'today':
                start_date = now.replace(hour=0, minute=0, second=0, microsecond=0)
                query = query.filter(AnalysisResult.created_at >= start_date)
            elif date_filter == 'week':
                start_date = now - timedelta(days=7)
                query = query.filter(AnalysisResult.created_at >= start_date)
            elif date_filter == 'month':
                start_date = now - timedelta(days=30)
                query = query.filter(AnalysisResult.created_at >= start_date)
        
        # Apply condition filter
        if condition_filter and condition_filter != 'all':
            if condition_filter == 'with_conditions':
                # Filter for analyses that have conditions (non-empty conditions array)
                query = query.filter(AnalysisResult.conditions.isnot(None))
            elif condition_filter == 'no_conditions':
                # Filter for analyses with no conditions (empty or null conditions)
                query = query.filter(
                    (AnalysisResult.conditions.is_(None)) |
                    (AnalysisResult.conditions == [])
                )
        
        # Get total count before pagination
        total_count = query.count()
        
        # Apply pagination and ordering
        results = query.order_by(AnalysisResult.created_at.desc()).offset(skip).limit(limit).all()
        
        # Format results for the API response
        result_list = []
        for analysis in results:
            try:
                conditions = analysis.conditions or []
                
                result_dict = {
                    "id": analysis.id,
                    "user_id": str(analysis.user_id) if analysis.user_id is not None else "anonymous",
                    "created_at": analysis.created_at.isoformat() if analysis.created_at else "",
                    "summary": analysis.summary or "N/A",
                    "face_detected": analysis.face_detected or False,
                    "num_conditions": len(conditions) if isinstance(conditions, list) else 0,
                    "originalImage": analysis.original_image,
                }
                result_list.append(result_dict)
            except Exception as item_err:
                logging.error(f"Error processing analysis item {analysis.id}: {str(item_err)}")
        
        logging.info(f"Returning {len(result_list)} analyses out of {total_count} total for doctor {current_user.email}")
        
        return AnalysisHistoryResponse(
            success=True,
            data=result_list,
            total_count=total_count
        )
        
    except HTTPException as http_exc:
        raise http_exc
    except Exception as e:
        logging.exception(f"Error getting patient analyses for doctor: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get patient analyses: {str(e)}"
        )

@router.get("/doctor/stats", response_model=ApiResponse, summary="Get Doctor Dashboard Stats", description="Get statistics for doctor dashboard (Doctor/Admin only)")
async def get_doctor_stats(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_doctor_or_admin())
):
    """
    Get statistics for the doctor dashboard with Redis caching.
    - Admins and authorized doctors see stats for ALL analyses
    - Regular doctors see stats for their own analyses only
    """
    try:
        # Check if doctor has permission to access all analyses
        has_all_access = can_doctor_access_all_analyses(current_user)
        access_type = "ALL analyses" if has_all_access else "own analyses only"
        logging.info(f"Doctor {current_user.email} requesting dashboard stats ({access_type})")
        
        # Try to get from cache first (cache key includes access level)
        cache_key_suffix = "all" if has_all_access else str(current_user.id)
        cached_stats = cache_service.get_doctor_stats(f"{current_user.id}_{cache_key_suffix}")
        if cached_stats and isinstance(cached_stats, dict):
            logging.info(f"📦 Cache HIT: Doctor stats for {current_user.email}")
            try:
                return ApiResponse(success=True, data=cached_stats)
            except Exception as cache_error:
                logging.warning(f"Cached stats data validation failed: {cache_error}. Fetching fresh data.")
                # Continue to fetch fresh data
        
        from datetime import datetime, timedelta
        now = datetime.utcnow()
        today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        week_start = now - timedelta(days=7)
        
        # Get analyses based on access level
        query = db.query(AnalysisResult)
        if not has_all_access:
            # Regular doctors can only see their own analyses
            query = query.filter(cast(AnalysisResult.user_id, Integer) == current_user.id)
        
        all_analyses = query.all()
        
        # Calculate statistics
        total_analyses = len(all_analyses)
        today_analyses = len([a for a in all_analyses if a.created_at and a.created_at >= today_start])
        week_analyses = len([a for a in all_analyses if a.created_at and a.created_at >= week_start])
        
        # Count analyses with conditions
        with_conditions = 0
        for analysis in all_analyses:
            try:
                conditions = analysis.conditions or []
                if isinstance(conditions, list) and len(conditions) > 0:
                    with_conditions += 1
            except:
                pass
        
        # Get unique patients count
        unique_patients = len(set(str(a.user_id) for a in all_analyses if a.user_id))
        
        stats = {
            "total_analyses": total_analyses,
            "today_analyses": today_analyses,
            "week_analyses": week_analyses,
            "with_conditions": with_conditions,
            "unique_patients": unique_patients,
            "face_detected": len([a for a in all_analyses if a.face_detected]),
            "no_face_detected": len([a for a in all_analyses if not a.face_detected])
        }
        
        # Cache the stats for 5 minutes (cache key includes access level)
        cache_service.set_doctor_stats(f"{current_user.id}_{cache_key_suffix}", stats, ttl=300)
        logging.info(f"💾 Cache SET: Doctor stats for {current_user.email}")
        
        logging.info(f"Returning stats for doctor {current_user.email}: {stats}")
        
        return ApiResponse(
            success=True,
            data=stats
        )
        
    except HTTPException as http_exc:
        raise http_exc
    except Exception as e:
        logging.exception(f"Error getting doctor stats: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get doctor stats: {str(e)}"
        )

# === Doctor Review Endpoints ===

@router.post("/doctor/analysis/{analysis_id}/review", response_model=ApiResponse, summary="Add Doctor Review", description="Add doctor review, comments, and tags to an analysis (Doctor/Admin only)")
async def add_doctor_review(
    analysis_id: int,
    review_data: DoctorCaseReviewCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_doctor_or_admin())
):
    """
    Allows doctors to add professional comments, tags, and verification status to an analysis.
    """
    try:
        # Ensure the analysis exists
        analysis = db.query(AnalysisResult).filter(AnalysisResult.id == analysis_id).first()
        if not analysis:
            raise HTTPException(status_code=404, detail="Analysis result not found.")
        
        # Create a new DoctorCaseReview entry
        new_review = DoctorCaseReview(
            analysis_id=analysis_id,
            doctor_id=current_user.id,
            comment=review_data.comment,
            tags=review_data.tags,
            verification_status=review_data.verification_status,
            priority_level=review_data.priority_level,
            follow_up_required=review_data.follow_up_required,
            follow_up_notes=review_data.follow_up_notes
        )

        db.add(new_review)
        db.commit()
        db.refresh(new_review)

        logging.info(f"Doctor {current_user.id} added review for analysis {analysis_id}")
        return ApiResponse(success=True, message="Review added successfully.", data=new_review)
    except HTTPException as e:
        raise e
    except Exception as e:
        logging.error(f"Error adding doctor review for analysis {analysis_id}: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to add review: {str(e)}")

@router.put("/doctor/analysis/{analysis_id}/review/{review_id}", response_model=ApiResponse, summary="Update Doctor Review", description="Update an existing doctor review (Doctor/Admin only)")
async def update_doctor_review(
    analysis_id: int,
    review_id: int,
    review_data: DoctorCaseReviewCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_doctor_or_admin())
):
    """
    Allows doctors to update their existing review for an analysis.
    """
    try:
        # Get the existing review
        existing_review = db.query(DoctorCaseReview).filter(
            DoctorCaseReview.id == review_id,
            DoctorCaseReview.analysis_id == analysis_id
        ).first()
        
        if not existing_review:
            raise HTTPException(status_code=404, detail="Review not found.")
        
        # Check if the current user owns this review or is admin
        if existing_review.doctor_id != current_user.id and current_user.role not in ['admin', 'super_admin']:
            raise HTTPException(status_code=403, detail="You can only update your own reviews.")
        
        # Update the review fields
        if review_data.comment is not None:
            existing_review.comment = review_data.comment
        if review_data.tags is not None:
            existing_review.tags = review_data.tags
        if review_data.verification_status is not None:
            existing_review.verification_status = review_data.verification_status
        if review_data.priority_level is not None:
            existing_review.priority_level = review_data.priority_level
        if review_data.follow_up_required is not None:
            existing_review.follow_up_required = review_data.follow_up_required
        if review_data.follow_up_notes is not None:
            existing_review.follow_up_notes = review_data.follow_up_notes
        
        # Update the reviewed_at timestamp
        existing_review.reviewed_at = datetime.utcnow()
        
        db.commit()
        db.refresh(existing_review)

        logging.info(f"Doctor {current_user.id} updated review {review_id} for analysis {analysis_id}")
        return ApiResponse(success=True, message="Review updated successfully.", data=existing_review)
    except HTTPException as e:
        raise e
    except Exception as e:
        logging.error(f"Error updating doctor review {review_id} for analysis {analysis_id}: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to update review: {str(e)}")

@router.get("/analysis/{analysis_id}/review-count", response_model=ApiResponse, summary="Get Doctor Review Count", description="Get the number of doctor reviews for a specific analysis (Doctor/Admin only)")
async def get_doctor_review_count(
    analysis_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_doctor_or_admin())
):
    """
    Returns the count of doctor reviews for a given analysis ID.
    """
    try:
        review_count = db.query(DoctorCaseReview).filter(DoctorCaseReview.analysis_id == analysis_id).count()
        return ApiResponse(success=True, data={"review_count": review_count})
    except Exception as e:
        logging.error(f"Error fetching review count for analysis {analysis_id}: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to fetch review count: {str(e)}")

@router.get("/doctor/analysis/{analysis_id}/full", response_model=ApiResponse, summary="Get Full Analysis Details", description="Get complete analysis details including images and review data (Doctor/Admin only)")
async def get_full_analysis_details(
    analysis_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_doctor_or_admin())
):
    """
    Get complete analysis details for doctor review with Redis caching.
    - Admins and authorized doctors can access any analysis
    - Regular doctors can only access their own analyses
    """
    try:
        # Check if doctor has permission to access all analyses
        has_all_access = can_doctor_access_all_analyses(current_user)
        access_type = "ALL analyses" if has_all_access else "own analyses only"
        logging.info(f"Doctor {current_user.email} requesting full details for analysis {analysis_id} ({access_type})")
        
        # Try to get from cache first (but check permissions before returning)
        cached_details = cache_service.get_analysis_details(analysis_id)
        if cached_details and isinstance(cached_details, dict):
            # Check access permissions even for cached data
            if not has_all_access:
                # For restricted doctors, we would check if analysis is assigned to them
                # Since assignment system is not implemented, we'll allow access for doctor endpoints
                logging.info(f"Restricted doctor {current_user.email} accessing cached analysis {analysis_id} - assignment system pending")
                pass  # Allow access for now
            
            logging.info(f"📦 Cache HIT: Analysis details for {analysis_id}")
            try:
                return ApiResponse(success=True, data=cached_details)
            except Exception as cache_error:
                logging.warning(f"Cached analysis details validation failed: {cache_error}. Fetching fresh data.")
                # Continue to fetch fresh data
        
        # Get analysis with relationships using optimized query
        from sqlalchemy import cast, Integer
        
        analysis_query = (
            db.query(AnalysisResult, User.email.label('patient_email'), User.first_name, User.last_name)
            .outerjoin(User, cast(AnalysisResult.user_id, Integer) == User.id)
            .filter(AnalysisResult.id == analysis_id)
        )
        
        analysis_result = analysis_query.first()
        if not analysis_result:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Analysis not found"
            )
        
        analysis = analysis_result.AnalysisResult
        
        # Check access permissions for fresh data
        # Note: Doctor endpoints should allow doctors to view patient analyses for review
        # The has_all_access flag controls whether they can see ALL analyses vs assigned ones
        # For now, since we don't have analysis assignment system, doctors can view any analysis
        # TODO: Implement proper analysis assignment system for restricted doctors
        if not has_all_access:
            # For restricted doctors, we would check if analysis is assigned to them
            # Since assignment system is not implemented, we'll allow access for doctor endpoints
            # This maintains the existing workflow while the assignment system is developed
            logging.info(f"Restricted doctor {current_user.email} accessing analysis {analysis_id} - assignment system pending")
            pass  # Allow access for now
        
        # Get all doctor reviews with doctor info in a single query
        reviews_query = (
            db.query(DoctorCaseReview, User.first_name, User.last_name, User.email)
            .join(User, DoctorCaseReview.doctor_id == User.id)
            .filter(DoctorCaseReview.analysis_id == analysis_id)
            .order_by(DoctorCaseReview.reviewed_at.desc())
        )
        
        review_results = reviews_query.all()
        
        # Format doctor reviews data efficiently
        reviews_data = []
        for review_result in review_results:
            review = review_result.DoctorCaseReview
            review_data = {
                "id": review.id,
                "doctor_id": review.doctor_id,
                "doctor_name": f"Dr. {review_result.first_name} {review_result.last_name}" if review_result.first_name else review_result.email,
                "reviewed_at": review.reviewed_at.isoformat(),
                "comment": review.comment,
                "tags": review.tags,
                "verification_status": review.verification_status,
                "priority_level": review.priority_level,
                "follow_up_required": review.follow_up_required,
                "follow_up_notes": review.follow_up_notes
            }
            reviews_data.append(review_data)
        
        # Format response with all data
        response_data = {
            "id": analysis.id,
            "created_at": analysis.created_at.isoformat(),
            "updated_at": analysis.updated_at.isoformat() if analysis.updated_at else None,
            
            # Patient info
            "patient": {
                "id": analysis.user_id,
                "email": analysis_result.patient_email or "anonymous",
                "name": f"{analysis_result.first_name} {analysis_result.last_name}" if analysis_result.first_name else None
            },
            
            # Analysis metadata
            "analysis_time": analysis.analysis_time,
            "face_detected": analysis.face_detected,
            "age": analysis.age,
            "gender": analysis.gender,
            "skin_concerns": analysis.skin_concerns,
            
            # Analysis results
            "summary": analysis.summary,
            "skin_type": analysis.skin_type,
            "skin_tone": analysis.skin_tone,
            "conditions": analysis.conditions,
            "medgemma_diagnosis": analysis.medgemma_diagnosis,
            "medgemma_treatment": analysis.medgemma_treatment,
            "recommended_products": analysis.recommended_products,
            
            # Images
            "original_image": analysis.original_image,
            "processed_image": analysis.processed_image,
            "heatmap_data": analysis.heatmap_data,
            
            # Doctor reviews data (now multiple reviews)
            "doctor_reviews": reviews_data,
            "review_count": len(reviews_data),
            
            # For backward compatibility, include the first review as "doctor_review"
            "doctor_review": reviews_data[0] if reviews_data else None
        }
        
        # Cache for 10 minutes
        cache_service.set_analysis_details(analysis_id, response_data, ttl=600)
        logging.info(f"💾 Cache SET: Analysis details for {analysis_id}")
        
        return ApiResponse(
            success=True,
            data=response_data
        )
        
    except HTTPException as http_exc:
        raise http_exc
    except Exception as e:
        logging.exception(f"Error getting full analysis details: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get analysis details: {str(e)}"
        )

@router.get("/doctor/quick-review", response_model=ApiResponse, summary="Get Quick Review Queue", description="Get analyses that need quick review with minimal data for fast processing (Doctor/Admin only)")
async def get_quick_review_queue(
    page: int = 1,
    per_page: int = 30,
    unreviewed_only: bool = True,
    priority_filter: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_doctor_or_admin())
):
    """
    Get a queue of analyses for quick review by doctors with Redis caching.
    - Admins and authorized doctors see ALL analyses
    - Regular doctors see only their own analyses
    """
    try:
        # Check if doctor has permission to access all analyses
        has_all_access = can_doctor_access_all_analyses(current_user)
        access_type = "ALL analyses" if has_all_access else "own analyses only"
        logging.info(f"Doctor {current_user.email} requesting quick review queue ({access_type})")
        
        # Calculate pagination
        if page < 1:
            page = 1
        if per_page < 1 or per_page > 100:
            per_page = 30
        
        skip = (page - 1) * per_page
        
        # Try to get from cache first
        cache_filters = {
            "page": page,
            "per_page": per_page,
            "unreviewed_only": unreviewed_only,
            "priority_filter": priority_filter
        }
        cached_queue = cache_service.get_quick_review_queue(current_user.id, **cache_filters)
        if cached_queue and isinstance(cached_queue, dict):
            logging.info(f"📦 Cache HIT: Quick review queue for {current_user.email}")
            try:
                return ApiResponse(success=True, data=cached_queue)
            except Exception as cache_error:
                logging.warning(f"Cached queue data validation failed: {cache_error}. Fetching fresh data.")
                # Continue to fetch fresh data
        
        # Build optimized query with joins to reduce N+1 queries
        from sqlalchemy import func, case
        
        # Create a subquery to get review counts and first review info per analysis
        review_subquery = (
            db.query(
                DoctorCaseReview.analysis_id,
                func.count(DoctorCaseReview.id).label('review_count'),
                func.min(DoctorCaseReview.id).label('first_review_id')
            )
            .group_by(DoctorCaseReview.analysis_id)
            .subquery()
        )
        
        # Create another subquery to get first review details
        first_review_subquery = (
            db.query(
                DoctorCaseReview.analysis_id,
                DoctorCaseReview.priority_level,
                DoctorCaseReview.verification_status,
                DoctorCaseReview.follow_up_required
            )
            .join(review_subquery, DoctorCaseReview.id == review_subquery.c.first_review_id)
            .subquery()
        )
        
        # Main query with all joins - using explicit type casting for user_id
        from sqlalchemy import cast, Integer
        
        query = (
            db.query(
                AnalysisResult,
                User.email.label('patient_email'),
                func.coalesce(review_subquery.c.review_count, 0).label('review_count'),
                func.coalesce(first_review_subquery.c.priority_level, 'normal').label('priority_level'),
                func.coalesce(first_review_subquery.c.verification_status, 'not_reviewed').label('verification_status'),
                func.coalesce(first_review_subquery.c.follow_up_required, False).label('follow_up_required')
            )
            .outerjoin(User, cast(AnalysisResult.user_id, Integer) == User.id)
            .outerjoin(review_subquery, AnalysisResult.id == review_subquery.c.analysis_id)
            .outerjoin(first_review_subquery, AnalysisResult.id == first_review_subquery.c.analysis_id)
        )
        
        # Apply access control first
        if not has_all_access:
            # Regular doctors can only see their own analyses
            query = query.filter(cast(AnalysisResult.user_id, Integer) == current_user.id)
        
        # Apply filters
        if unreviewed_only:
            query = query.filter(review_subquery.c.review_count.is_(None))
        
        if priority_filter and priority_filter != 'all':
            query = query.filter(first_review_subquery.c.priority_level == priority_filter)
        
        # Get total count for pagination
        total_count = query.count()
        
        # Execute query with pagination
        results = query.order_by(AnalysisResult.created_at.desc()).offset(skip).limit(per_page).all()
        
        # Format results efficiently
        review_queue = []
        for result in results:
            analysis = result.AnalysisResult
            
            item = {
                "id": analysis.id,
                "created_at": analysis.created_at.isoformat(),
                "patient_id": analysis.user_id,
                "patient_email": result.patient_email or "anonymous",
                "face_detected": analysis.face_detected,
                "num_conditions": len(analysis.conditions) if analysis.conditions else 0,
                "summary": analysis.summary[:200] + "..." if len(analysis.summary) > 200 else analysis.summary,
                "has_image": bool(analysis.original_image),
                "priority_level": result.priority_level,
                "is_reviewed": result.review_count > 0,
                "verification_status": result.verification_status,
                "follow_up_required": result.follow_up_required,
                "review_count": result.review_count
            }
            review_queue.append(item)
        
        # Calculate pagination info
        total_pages = (total_count + per_page - 1) // per_page
        has_next = page < total_pages
        has_prev = page > 1
        
        queue_data = {
            "queue": review_queue,
            "total_count": total_count,
            "page": page,
            "per_page": per_page,
            "total_pages": total_pages,
            "has_next": has_next,
            "has_prev": has_prev,
            "unreviewed_only": unreviewed_only,
            "priority_filter": priority_filter
        }
        
        # Cache for 3 minutes (shorter TTL for fresher data)
        cache_service.set_quick_review_queue(current_user.id, queue_data, ttl=180, **cache_filters)
        logging.info(f"💾 Cache SET: Quick review queue for {current_user.email}")
        
        logging.info(f"Returning {len(review_queue)} analyses for quick review (page {page}/{total_pages}, total: {total_count})")
        
        return ApiResponse(
            success=True,
            data=queue_data
        )
        
    except HTTPException as http_exc:
        raise http_exc
    except Exception as e:
        logging.exception(f"Error getting quick review queue: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get quick review queue: {str(e)}"
        )

# === Super Admin Endpoints (Big Daddy Only) ===

@router.get("/super-admin/users", response_model=ApiResponse, summary="Get All Users", description="Get all users in the system (Super Admin only)")
async def get_all_users(
    skip: int = 0,
    limit: int = 100,
    search: Optional[str] = None,
    role_filter: Optional[str] = None,
    active_only: bool = False,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_super_admin())
):
    """
    Get all users in the system with Redis caching. Only accessible by super admin (Big Daddy).
    """
    try:
        logging.info(f"Super Admin {current_user.email} requesting all users")
        
        # Try to get from cache first
        cache_filters = {
            "skip": skip,
            "limit": limit,
            "search": search,
            "role_filter": role_filter,
            "active_only": active_only
        }
        cached_users = cache_service.get_super_admin_users(**cache_filters)
        if cached_users and isinstance(cached_users, dict) and "users" in cached_users:
            logging.info(f"📦 Cache HIT: Super admin users list")
            # Ensure cached data is properly formatted
            try:
                return ApiResponse(success=True, data=cached_users)
            except Exception as cache_error:
                logging.warning(f"Cached users data validation failed: {cache_error}. Clearing cache and fetching fresh data.")
                # Clear invalid cache
                cache_service.invalidate_super_admin_cache()
        
        # Build query
        query = db.query(User)
        
        # Apply filters
        if active_only:
            query = query.filter(User.is_active == True)
        
        if role_filter and role_filter != 'all':
            query = query.filter(User.role == role_filter)
        
        if search:
            search_pattern = f"%{search}%"
            query = query.filter(
                (User.first_name.ilike(search_pattern)) |
                (User.last_name.ilike(search_pattern)) |
                (User.email.ilike(search_pattern)) |
                (User.specialization.ilike(search_pattern))
            )
        
        # Get total count
        total_count = query.count()
        
        # Apply pagination
        users = query.offset(skip).limit(limit).all()
        
        # Convert to response format
        user_responses = []
        for user in users:
            user_response = {
                "id": user.id,
                "email": user.email,
                "first_name": user.first_name,
                "last_name": user.last_name,
                "specialization": user.specialization,
                "license_number": user.license_number,
                "phone": user.phone,
                "role": user.role,
                "is_active": user.is_active,
                "created_at": user.created_at.isoformat(),
                "updated_at": user.updated_at.isoformat() if user.updated_at else None,
                "last_login": user.last_login.isoformat() if user.last_login else None
            }
            user_responses.append(user_response)
        
        users_data = {
            "users": user_responses,
            "total_count": total_count
        }
        
        # Cache for 3 minutes (shorter TTL for real-time feel)
        cache_service.set_super_admin_users(users_data, ttl=180, **cache_filters)
        logging.info(f"💾 Cache SET: Super admin users list")
        
        logging.info(f"Returning {len(user_responses)} users out of {total_count} total")
        
        return ApiResponse(
            success=True,
            data=users_data
        )
        
    except HTTPException as http_exc:
        raise http_exc
    except Exception as e:
        logging.exception(f"Error listing all users: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list users: {str(e)}"
        )

@router.post("/super-admin/users/{user_id}/change-role", response_model=ApiResponse, summary="Change User Role", description="Change any user's role (Super Admin only)")
async def change_user_role(
    user_id: int,
    new_role: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_super_admin())
):
    """
    Change any user's role. Only accessible by super admin (Big Daddy).
    """
    try:
        logging.info(f"Super Admin {current_user.email} changing role for user ID: {user_id} to {new_role}")
        
        # Validate role
        valid_roles = ["super_admin", "admin", "doctor", "user"]
        if new_role not in valid_roles:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid role. Must be one of: {', '.join(valid_roles)}"
            )
        
        user = db.query(User).filter(User.id == user_id).first()
        
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        
        old_role = user.role
        user.role = new_role
        db.commit()
        
        # Invalidate relevant caches
        cache_service.invalidate_super_admin_cache()
        cache_service.invalidate_admin_cache()
        cache_service.invalidate_pattern("DermaDetectAI:system_info")
        
        logging.info(f"Successfully changed user {user.email} role from {old_role} to {new_role}")
        
        return ApiResponse(
            success=True,
            data={
                "user_id": user_id,
                "email": user.email,
                "old_role": old_role,
                "new_role": new_role,
                "message": f"User role changed from {old_role} to {new_role}"
            }
        )
        
    except HTTPException as http_exc:
        raise http_exc
    except Exception as e:
        logging.exception(f"Error changing user role: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to change user role: {str(e)}"
        )

@router.get("/super-admin/system-info", response_model=ApiResponse, summary="Get System Information", description="Get comprehensive system information (Super Admin only)")
async def get_system_info(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_super_admin())
):
    """
    Get comprehensive system information with Redis caching. Only accessible by super admin (Big Daddy).
    """
    try:
        logging.info(f"Super Admin {current_user.email} requesting system information")
        
        # Try to get from cache first
        cached_system_info = cache_service.get_system_info()
        if cached_system_info and isinstance(cached_system_info, dict):
            logging.info(f"📦 Cache HIT: System information")
            try:
                return ApiResponse(success=True, data=cached_system_info)
            except Exception as cache_error:
                logging.warning(f"Cached system info validation failed: {cache_error}. Fetching fresh data.")
                # Continue to fetch fresh data
        
        from datetime import datetime, timedelta
        import psutil
        import os
        
        # Database statistics
        total_users = db.query(User).count()
        super_admins = db.query(User).filter(User.role == "super_admin").count()
        admins = db.query(User).filter(User.role == "admin").count()
        doctors = db.query(User).filter(User.role == "doctor").count()
        regular_users = db.query(User).filter(User.role == "user").count()
        active_users = db.query(User).filter(User.is_active == True).count()
        
        total_analyses = db.query(AnalysisResult).count()
        today_analyses = db.query(AnalysisResult).filter(
            AnalysisResult.created_at >= datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
        ).count()
        
        # System metrics
        cpu_percent = psutil.cpu_percent(interval=1)
        memory = psutil.virtual_memory()
        disk = psutil.disk_usage('/')
        
        # Add cache statistics
        cache_stats = cache_service.get_cache_stats()
        
        system_info = {
            "database_stats": {
                "total_users": total_users,
                "super_admins": super_admins,
                "admins": admins,
                "doctors": doctors,
                "regular_users": regular_users,
                "active_users": active_users,
                "total_analyses": total_analyses,
                "today_analyses": today_analyses
            },
            "system_metrics": {
                "cpu_percent": cpu_percent,
                "memory_total": memory.total,
                "memory_used": memory.used,
                "memory_percent": memory.percent,
                "disk_total": disk.total,
                "disk_used": disk.used,
                "disk_percent": (disk.used / disk.total) * 100
            },
            "cache_stats": cache_stats,
            "system_info": {
                "platform": os.name,
                "python_version": os.sys.version,
                "server_time": datetime.utcnow().isoformat()
            }
        }
        
        # Cache for 1 minute (short TTL for real-time metrics)
        cache_service.set_system_info(system_info, ttl=60)
        logging.info(f"💾 Cache SET: System information")
        
        logging.info(f"Returning system information for super admin {current_user.email}")
        
        return ApiResponse(
            success=True,
            data=system_info
        )
        
    except HTTPException as http_exc:
        raise http_exc
    except Exception as e:
        logging.exception(f"Error getting system info: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get system info: {str(e)}"
        )

@router.delete("/super-admin/users/{user_id}", response_model=ApiResponse, summary="Delete User Permanently", description="Permanently delete any user (Super Admin only)")
async def delete_user_permanently(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_super_admin())
):
    """
    Permanently delete any user. Only accessible by super admin (Big Daddy).
    WARNING: This is irreversible!
    """
    try:
        logging.info(f"Super Admin {current_user.email} permanently deleting user ID: {user_id}")
        
        user = db.query(User).filter(User.id == user_id).first()
        
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        
        # Prevent deleting yourself
        if user.id == current_user.id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot delete yourself"
            )
        
        user_email = user.email
        user_role = user.role
        
        # ULTIMATE FIX: Use complete raw SQL approach to bypass SQLAlchemy ORM entirely
        try:
            from sqlalchemy import text
            
            # Delete all related records and the user using raw SQL to avoid any ORM type issues
            delete_all_sql = text("""
                -- Delete analysis results that match either integer or string user_id
                DELETE FROM analysis_results 
                WHERE user_id = :user_id_int OR user_id = :user_id_str;
                
                -- Delete doctor case reviews
                DELETE FROM doctor_case_reviews 
                WHERE doctor_id = :doctor_id;
                
                -- Delete the user
                DELETE FROM users WHERE id = :user_id_final;
            """)
            
            result = db.execute(delete_all_sql, {
                'user_id_int': user_id, 
                'user_id_str': str(user_id),
                'doctor_id': user_id,
                'user_id_final': user_id
            })
            
            db.commit()
            logging.info(f"Successfully deleted user {user_id} and all related records using raw SQL")
            
        except Exception as e:
            logging.error(f"Error deleting user {user_id}: {e}")
            db.rollback()
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to delete user: {str(e)}"
            )
        
        logging.warning(f"Super Admin {current_user.email} permanently deleted user: {user_email} (Role: {user_role})")
        
        # Invalidate cache
        try:
            cache_service.invalidate_super_admin_cache()
        except:
            pass
        
        return ApiResponse(
            success=True,
            data={
                "deleted_user_id": user_id,
                "deleted_user_email": user_email,
                "deleted_user_role": user_role,
                "message": f"User {user_email} has been permanently deleted"
            }
        )
        
    except HTTPException as http_exc:
        raise http_exc
    except Exception as e:
        logging.exception(f"Error permanently deleting user: {e}")
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to delete user: {str(e)}"
        )

@router.get("/super-admin/cache-stats", response_model=ApiResponse, summary="Get Cache Statistics", description="Get Redis cache performance statistics (Super Admin only)")
async def get_cache_statistics(
    current_user: User = Depends(require_super_admin())
):
    """
    Get detailed Redis cache statistics and performance metrics.
    """
    try:
        logging.info(f"Super Admin {current_user.email} requesting cache statistics")
        
        cache_stats = cache_service.get_cache_stats()
        
        return ApiResponse(
            success=True,
            data=cache_stats
        )
        
    except Exception as e:
        logging.exception(f"Error getting cache stats: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get cache stats: {str(e)}"
        )

@router.post("/super-admin/clear-cache", response_model=ApiResponse, summary="Clear All Cache", description="Clear all Redis cache (Super Admin only)")
async def clear_all_cache(
    current_user: User = Depends(require_super_admin())
):
    """
    Clear all DermaDetectAISkinAI cache. Use with caution as this will impact performance temporarily.
    """
    try:
        logging.info(f"Super Admin {current_user.email} clearing all cache")
        
        success = cache_service.clear_all_cache()
        
        if success:
            return ApiResponse(
                success=True,
                data={"message": "All cache cleared successfully", "cleared_by": current_user.email}
            )
        else:
            return ApiResponse(
                success=False,
                data={"message": "Cache clearing failed - Redis not available"}
            )
        
    except Exception as e:
        logging.exception(f"Error clearing cache: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to clear cache: {str(e)}"
        ) 

# === Super Admin Case Management Endpoints ===

@router.get("/super-admin/cases", response_model=ApiResponse, summary="Get All Cases", description="Get all analysis cases with pagination and filtering (Super Admin only)")
async def get_all_cases(
    page: int = 1,
    per_page: int = 50,
    search: Optional[str] = None,
    date_filter: Optional[str] = None,
    condition_filter: Optional[str] = None,
    user_filter: Optional[str] = None,
    reviewed_only: bool = False,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_super_admin())
):
    """
    Get all analysis cases with comprehensive filtering and pagination (Super Admin only).
    """
    try:
        logging.info(f"Super Admin {current_user.email} requesting all cases")
        
        # Calculate pagination
        if page < 1:
            page = 1
        if per_page < 1 or per_page > 200:
            per_page = 50
        
        skip = (page - 1) * per_page
        
        # Build query with joins for efficient data retrieval
        from sqlalchemy import func, cast, Integer, or_, and_, String
        
        # Create subquery for review counts
        review_subquery = (
            db.query(
                DoctorCaseReview.analysis_id,
                func.count(DoctorCaseReview.id).label('review_count')
            )
            .group_by(DoctorCaseReview.analysis_id)
            .subquery()
        )
        
        # Main query with joins
        query = (
            db.query(
                AnalysisResult,
                User.email.label('user_email'),
                User.first_name.label('user_first_name'),
                User.last_name.label('user_last_name'),
                func.coalesce(review_subquery.c.review_count, 0).label('review_count')
            )
            .outerjoin(User, cast(AnalysisResult.user_id, Integer) == User.id)
            .outerjoin(review_subquery, AnalysisResult.id == review_subquery.c.analysis_id)
        )
        
        # Apply filters
        if search:
            search_pattern = f"%{search}%"
            query = query.filter(
                or_(
                    AnalysisResult.summary.ilike(search_pattern),
                    User.email.ilike(search_pattern),
                    User.first_name.ilike(search_pattern),
                    User.last_name.ilike(search_pattern),
                    cast(AnalysisResult.id, String).ilike(search_pattern)
                )
            )
        
        if date_filter:
            from datetime import datetime, timedelta
            today = datetime.now()
            if date_filter == 'today':
                query = query.filter(AnalysisResult.created_at >= today.replace(hour=0, minute=0, second=0, microsecond=0))
            elif date_filter == 'week':
                week_ago = today - timedelta(days=7)
                query = query.filter(AnalysisResult.created_at >= week_ago)
            elif date_filter == 'month':
                month_ago = today - timedelta(days=30)
                query = query.filter(AnalysisResult.created_at >= month_ago)
        
        if condition_filter:
            query = query.filter(AnalysisResult.summary.ilike(f"%{condition_filter}%"))
        
        if user_filter:
            query = query.filter(User.email.ilike(f"%{user_filter}%"))
        
        if reviewed_only:
            query = query.filter(review_subquery.c.review_count > 0)
        
        # Get total count
        total_count = query.count()
        
        # Execute query with pagination
        results = query.order_by(AnalysisResult.created_at.desc()).offset(skip).limit(per_page).all()
        
        # Format results
        cases = []
        for result in results:
            analysis = result.AnalysisResult
            user_name = f"{result.user_first_name} {result.user_last_name}".strip() if result.user_first_name and result.user_last_name else result.user_email
            
            case_data = {
                "id": analysis.id,
                "created_at": analysis.created_at.isoformat(),
                "user_id": analysis.user_id,
                "user_email": result.user_email or "anonymous",
                "user_name": user_name or "Unknown User",
                "summary": analysis.summary[:200] + "..." if len(analysis.summary) > 200 else analysis.summary,
                "face_detected": analysis.face_detected,
                "num_conditions": len(analysis.conditions) if analysis.conditions else 0,
                "has_image": bool(analysis.original_image),
                "skin_type": analysis.skin_type,
                "skin_tone": analysis.skin_tone,
                "review_count": result.review_count,
                "has_medgemma_diagnosis": bool(analysis.medgemma_diagnosis),
                "has_medgemma_treatment": bool(analysis.medgemma_treatment)
            }
            cases.append(case_data)
        
        # Calculate pagination info
        total_pages = (total_count + per_page - 1) // per_page
        has_next = page < total_pages
        has_prev = page > 1
        
        return ApiResponse(
            success=True,
            data={
                "cases": cases,
                "total_count": total_count,
                "page": page,
                "per_page": per_page,
                "total_pages": total_pages,
                "has_next": has_next,
                "has_prev": has_prev
            }
        )
        
    except Exception as e:
        logging.exception(f"Error getting all cases: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get cases: {str(e)}"
        )

@router.get("/super-admin/cases/{case_id}", response_model=ApiResponse, summary="Get Case Details", description="Get detailed information about a specific case (Super Admin only)")
async def get_case_details(
    case_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_super_admin())
):
    """
    Get detailed information about a specific analysis case (Super Admin only).
    """
    try:
        # Get the analysis with all related data
        analysis = db.query(AnalysisResult).filter(AnalysisResult.id == case_id).first()
        
        if not analysis:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Case {case_id} not found"
            )
        
        # Get user info
        user = None
        if analysis.user_id:
            try:
                user = db.query(User).filter(User.id == int(analysis.user_id)).first()
            except:
                pass
        
        # Get all doctor reviews
        reviews = db.query(DoctorCaseReview).filter(DoctorCaseReview.analysis_id == case_id).all()
        
        # Format reviews
        formatted_reviews = []
        for review in reviews:
            reviewer = db.query(User).filter(User.id == review.doctor_id).first()
            formatted_reviews.append({
                "id": review.id,
                "doctor_id": review.doctor_id,
                "doctor_name": f"{reviewer.first_name} {reviewer.last_name}".strip() if reviewer and reviewer.first_name and reviewer.last_name else reviewer.email if reviewer else "Unknown Doctor",
                "comment": review.comment,
                "tags": review.tags,
                "verification_status": review.verification_status,
                "priority_level": review.priority_level,
                "follow_up_required": review.follow_up_required,
                "follow_up_notes": review.follow_up_notes,
                "reviewed_at": review.reviewed_at.isoformat()
            })
        
        case_details = {
            "id": analysis.id,
            "created_at": analysis.created_at.isoformat(),
            "user_id": analysis.user_id,
            "patient": {
                "email": user.email if user else "anonymous",
                "name": f"{user.first_name} {user.last_name}".strip() if user and user.first_name and user.last_name else user.email if user else "Unknown User"
            } if user else {
                "email": "anonymous",
                "name": "Unknown User"
            },
            "summary": analysis.summary,
            "conditions": analysis.conditions,
            "face_detected": analysis.face_detected,
            "skin_type": analysis.skin_type,
            "skin_tone": analysis.skin_tone,
            "has_image": bool(analysis.original_image),
            "image_size": len(analysis.original_image) if analysis.original_image else 0,
            "original_image": analysis.original_image,
            "medgemma_diagnosis": analysis.medgemma_diagnosis,
            "medgemma_treatment": analysis.medgemma_treatment,
            "reviews": formatted_reviews,
            "review_count": len(formatted_reviews)
        }
        
        return ApiResponse(success=True, data=case_details)
        
    except HTTPException as http_exc:
        raise http_exc
    except Exception as e:
        logging.exception(f"Error getting case details: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get case details: {str(e)}"
        )

@router.delete("/super-admin/cases/{case_id}", response_model=ApiResponse, summary="Delete Case", description="Permanently delete an analysis case and all related data (Super Admin only)")
async def delete_case(
    case_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_super_admin())
):
    """
    Permanently delete an analysis case and all related data (Super Admin only).
    This action cannot be undone!
    """
    try:
        logging.warning(f"Super Admin {current_user.email} attempting to delete case {case_id}")
        
        # Get the analysis
        analysis = db.query(AnalysisResult).filter(AnalysisResult.id == case_id).first()
        
        if not analysis:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Case {case_id} not found"
            )
        
        # Get user info for logging
        user = None
        if analysis.user_id:
            try:
                user = db.query(User).filter(User.id == int(analysis.user_id)).first()
            except:
                pass
        
        user_info = user.email if user else f"user_id:{analysis.user_id}"
        
        # Delete the analysis (cascade will handle related reviews)
        db.delete(analysis)
        db.commit()
        
        # Clear related cache
        cache_service.invalidate_analysis_cache(case_id)
        cache_service.invalidate_analysis_history_cache()
        
        logging.warning(f"🗑️ Case {case_id} PERMANENTLY DELETED by Super Admin {current_user.email}. User: {user_info}")
        
        return ApiResponse(
            success=True,
            data={
                "message": f"Case {case_id} has been permanently deleted",
                "deleted_case_id": case_id,
                "user_info": user_info
            }
        )
        
    except HTTPException as http_exc:
        raise http_exc
    except Exception as e:
        logging.exception(f"Error deleting case: {e}")
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to delete case: {str(e)}"
        )

@router.post("/super-admin/cases/bulk-delete", response_model=ApiResponse, summary="Bulk Delete Cases", description="Delete multiple analysis cases at once (Super Admin only)")
async def bulk_delete_cases(
    case_ids: List[int],
    db: Session = Depends(get_db),
    current_user: User = Depends(require_super_admin())
):
    """
    Delete multiple analysis cases at once (Super Admin only).
    This action cannot be undone!
    """
    try:
        if not case_ids:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No case IDs provided"
            )
        
        if len(case_ids) > 100:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot delete more than 100 cases at once"
            )
        
        logging.warning(f"Super Admin {current_user.email} attempting to bulk delete {len(case_ids)} cases: {case_ids}")
        
        # Get all analyses to be deleted
        analyses = db.query(AnalysisResult).filter(AnalysisResult.id.in_(case_ids)).all()
        
        if not analyses:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No cases found with the provided IDs"
            )
        
        deleted_cases = []
        for analysis in analyses:
            # Get user info for logging
            user = None
            if analysis.user_id:
                try:
                    user = db.query(User).filter(User.id == int(analysis.user_id)).first()
                except:
                    pass
            
            user_info = user.email if user else f"user_id:{analysis.user_id}"
            deleted_cases.append({
                "id": analysis.id,
                "user_info": user_info,
                "created_at": analysis.created_at.isoformat()
            })
        
        # Delete all analyses (cascade will handle related reviews)
        for analysis in analyses:
            db.delete(analysis)
        
        db.commit()
        
        # Clear related cache
        for case_id in case_ids:
            cache_service.invalidate_analysis_cache(case_id)
        cache_service.invalidate_analysis_history_cache()
        
        logging.warning(f"🗑️ {len(deleted_cases)} cases PERMANENTLY DELETED by Super Admin {current_user.email}")
        
        return ApiResponse(
            success=True,
            data={
                "message": f"Successfully deleted {len(deleted_cases)} cases",
                "deleted_count": len(deleted_cases),
                "deleted_cases": deleted_cases
            }
        )
        
    except HTTPException as http_exc:
        raise http_exc
    except Exception as e:
        logging.exception(f"Error bulk deleting cases: {e}")
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to bulk delete cases: {str(e)}"
        )

# === Admin Case Viewing Endpoints ===

@router.get("/admin/cases", response_model=ApiResponse, summary="View All Cases", description="View all analysis cases with pagination and filtering (Admin only - read-only)")
async def admin_view_cases(
    page: int = 1,
    per_page: int = 50,
    search: Optional[str] = None,
    date_filter: Optional[str] = None,
    condition_filter: Optional[str] = None,
    user_filter: Optional[str] = None,
    reviewed_only: bool = False,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin())
):
    """
    View all analysis cases with comprehensive filtering and pagination (Admin only - read-only).
    """
    try:
        logging.info(f"Admin {current_user.email} requesting all cases (view-only)")
        
        # Calculate pagination
        if page < 1:
            page = 1
        if per_page < 1 or per_page > 200:
            per_page = 50
        
        skip = (page - 1) * per_page
        
        # Build query with joins for efficient data retrieval
        from sqlalchemy import func, cast, Integer, or_, and_, String
        
        # Create subquery for review counts
        review_subquery = (
            db.query(
                DoctorCaseReview.analysis_id,
                func.count(DoctorCaseReview.id).label('review_count')
            )
            .group_by(DoctorCaseReview.analysis_id)
            .subquery()
        )
        
        # Main query with joins
        query = (
            db.query(
                AnalysisResult,
                User.email.label('user_email'),
                User.first_name.label('user_first_name'),
                User.last_name.label('user_last_name'),
                func.coalesce(review_subquery.c.review_count, 0).label('review_count')
            )
            .outerjoin(User, cast(AnalysisResult.user_id, Integer) == User.id)
            .outerjoin(review_subquery, AnalysisResult.id == review_subquery.c.analysis_id)
        )
        
        # Apply filters
        if search:
            search_pattern = f"%{search}%"
            query = query.filter(
                or_(
                    AnalysisResult.summary.ilike(search_pattern),
                    User.email.ilike(search_pattern),
                    User.first_name.ilike(search_pattern),
                    User.last_name.ilike(search_pattern),
                    cast(AnalysisResult.id, String).ilike(search_pattern)
                )
            )
        
        if date_filter:
            from datetime import datetime, timedelta
            today = datetime.now()
            if date_filter == 'today':
                query = query.filter(AnalysisResult.created_at >= today.replace(hour=0, minute=0, second=0, microsecond=0))
            elif date_filter == 'week':
                week_ago = today - timedelta(days=7)
                query = query.filter(AnalysisResult.created_at >= week_ago)
            elif date_filter == 'month':
                month_ago = today - timedelta(days=30)
                query = query.filter(AnalysisResult.created_at >= month_ago)
        
        if condition_filter:
            query = query.filter(AnalysisResult.summary.ilike(f"%{condition_filter}%"))
        
        if user_filter:
            query = query.filter(User.email.ilike(f"%{user_filter}%"))
        
        if reviewed_only:
            query = query.filter(review_subquery.c.review_count > 0)
        
        # Get total count
        total_count = query.count()
        
        # Execute query with pagination
        results = query.order_by(AnalysisResult.created_at.desc()).offset(skip).limit(per_page).all()
        
        # Format results
        cases = []
        for result in results:
            analysis = result.AnalysisResult
            user_name = f"{result.user_first_name} {result.user_last_name}".strip() if result.user_first_name and result.user_last_name else result.user_email
            
            case_data = {
                "id": analysis.id,
                "created_at": analysis.created_at.isoformat(),
                "user_id": analysis.user_id,
                "user_email": result.user_email or "anonymous",
                "user_name": user_name or "Unknown User",
                "summary": analysis.summary[:200] + "..." if len(analysis.summary) > 200 else analysis.summary,
                "face_detected": analysis.face_detected,
                "num_conditions": len(analysis.conditions) if analysis.conditions else 0,
                "has_image": bool(analysis.original_image),
                "skin_type": analysis.skin_type,
                "skin_tone": analysis.skin_tone,
                "review_count": result.review_count,
                "has_medgemma_diagnosis": bool(analysis.medgemma_diagnosis),
                "has_medgemma_treatment": bool(analysis.medgemma_treatment)
            }
            cases.append(case_data)
        
        # Calculate pagination info
        total_pages = (total_count + per_page - 1) // per_page
        has_next = page < total_pages
        has_prev = page > 1
        
        return ApiResponse(
            success=True,
            data={
                "cases": cases,
                "total_count": total_count,
                "page": page,
                "per_page": per_page,
                "total_pages": total_pages,
                "has_next": has_next,
                "has_prev": has_prev
            }
        )
        
    except Exception as e:
        logging.exception(f"Error getting all cases for admin: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get cases: {str(e)}"
        )

@router.get("/admin/cases/{case_id}", response_model=ApiResponse, summary="View Case Details", description="View detailed information about a specific case (Admin only - read-only)")
async def admin_view_case_details(
    case_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin())
):
    """
    View detailed information about a specific analysis case (Admin only - read-only).
    """
    try:
        # Get the analysis with all related data
        analysis = db.query(AnalysisResult).filter(AnalysisResult.id == case_id).first()
        
        if not analysis:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Case {case_id} not found"
            )
        
        # Get user info
        user = None
        if analysis.user_id:
            try:
                user = db.query(User).filter(User.id == int(analysis.user_id)).first()
            except:
                pass
        
        # Get all doctor reviews
        reviews = db.query(DoctorCaseReview).filter(DoctorCaseReview.analysis_id == case_id).all()
        
        # Format reviews
        formatted_reviews = []
        for review in reviews:
            reviewer = db.query(User).filter(User.id == review.doctor_id).first()
            formatted_reviews.append({
                "id": review.id,
                "doctor_id": review.doctor_id,
                "doctor_name": f"{reviewer.first_name} {reviewer.last_name}".strip() if reviewer and reviewer.first_name and reviewer.last_name else reviewer.email if reviewer else "Unknown Doctor",
                "comment": review.comment,
                "tags": review.tags,
                "verification_status": review.verification_status,
                "priority_level": review.priority_level,
                "follow_up_required": review.follow_up_required,
                "follow_up_notes": review.follow_up_notes,
                "reviewed_at": review.reviewed_at.isoformat()
            })
        
        case_details = {
            "id": analysis.id,
            "created_at": analysis.created_at.isoformat(),
            "user_id": analysis.user_id,
            "patient": {
                "email": user.email if user else "anonymous",
                "name": f"{user.first_name} {user.last_name}".strip() if user and user.first_name and user.last_name else user.email if user else "Unknown User"
            } if user else {
                "email": "anonymous",
                "name": "Unknown User"
            },
            "summary": analysis.summary,
            "conditions": analysis.conditions,
            "face_detected": analysis.face_detected,
            "skin_type": analysis.skin_type,
            "skin_tone": analysis.skin_tone,
            "has_image": bool(analysis.original_image),
            "image_size": len(analysis.original_image) if analysis.original_image else 0,
            "original_image": analysis.original_image,
            "medgemma_diagnosis": analysis.medgemma_diagnosis,
            "medgemma_treatment": analysis.medgemma_treatment,
            "reviews": formatted_reviews,
            "review_count": len(formatted_reviews)
        }
        
        return ApiResponse(success=True, data=case_details)
        
    except HTTPException as http_exc:
        raise http_exc
    except Exception as e:
        logging.exception(f"Error getting case details for admin: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get case details: {str(e)}"
        )

# === Doctor Permission Management Endpoints (Admin Only) ===

@router.get("/admin/doctors", response_model=ApiResponse, summary="List All Doctors", description="Get list of all doctors with their permissions (Admin+ only)")
async def list_doctors(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin())
):
    """
    Get a list of all doctors and their current permissions.
    """
    try:
        logging.info(f"Admin {current_user.email} requesting doctors list")
        
        # Get all doctors
        doctors = db.query(User).filter(User.role == "doctor").all()
        
        doctor_list = []
        for doctor in doctors:
            doctor_data = {
                "id": doctor.id,
                "email": doctor.email,
                "first_name": doctor.first_name,
                "last_name": doctor.last_name,
                "full_name": f"{doctor.first_name} {doctor.last_name}".strip() if doctor.first_name and doctor.last_name else doctor.email,
                "specialization": doctor.specialization,
                "license_number": doctor.license_number,
                "is_active": doctor.is_active,
                "can_access_all_analyses": doctor.can_access_all_analyses,
                "created_at": doctor.created_at.isoformat(),
                "last_login": doctor.last_login.isoformat() if doctor.last_login else None
            }
            doctor_list.append(doctor_data)
        
        return ApiResponse(
            success=True,
            data={
                "doctors": doctor_list,
                "total_count": len(doctor_list)
            }
        )
        
    except Exception as e:
        logging.exception(f"Error listing doctors: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list doctors: {str(e)}"
        )

@router.put("/admin/doctors/{doctor_id}/permissions", response_model=ApiResponse, summary="Update Doctor Permissions", description="Grant or revoke all-access permissions for a doctor (Admin+ only)")
async def update_doctor_permissions(
    doctor_id: int,
    permissions: dict,  # {"can_access_all_analyses": True/False}
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin())
):
    """
    Update a doctor's permissions to access all analyses.
    """
    try:
        logging.info(f"Admin {current_user.email} updating permissions for doctor {doctor_id}")
        
        # Get the doctor
        doctor = db.query(User).filter(User.id == doctor_id, User.role == "doctor").first()
        
        if not doctor:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Doctor with ID {doctor_id} not found"
            )
        
        # Update permissions
        if "can_access_all_analyses" in permissions:
            old_permission = doctor.can_access_all_analyses
            doctor.can_access_all_analyses = permissions["can_access_all_analyses"]
            
            # Log the permission change
            action = "GRANTED" if permissions["can_access_all_analyses"] else "REVOKED"
            logging.warning(f"🔐 PERMISSION CHANGE: Admin {current_user.email} {action} all-access permission for doctor {doctor.email} (ID: {doctor_id})")
        
        db.commit()
        db.refresh(doctor)
        
        return ApiResponse(
            success=True,
            data={
                "doctor_id": doctor.id,
                "email": doctor.email,
                "can_access_all_analyses": doctor.can_access_all_analyses,
                "message": f"Permissions updated successfully for Dr. {doctor.email}"
            }
        )
        
    except HTTPException as http_exc:
        raise http_exc
    except Exception as e:
        logging.exception(f"Error updating doctor permissions: {e}")
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update permissions: {str(e)}"
        )

# === Doctor Creation with Password Setup ===

@router.post("/admin/doctors/create", response_model=ApiResponse, summary="Create Doctor with Password", description="Create a new doctor account with password setup (Admin+ only)")
async def create_doctor_with_password(
    doctor_data: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin())
):
    """
    Create a new doctor account with complete profile and password setup.
    
    Expected doctor_data structure:
    {
        "email": "doctor@example.com",
        "password": "secure_password",
        "first_name": "John",
        "last_name": "Doe",
        "specialization": "Dermatology",
        "license_number": "MD123456",
        "phone": "+216-XX-XXX-XXX",
        "address_line1": "123 Medical Street",
        "address_line2": "Suite 100",
        "city": "Tunis",
        "state_province": "Tunis",
        "postal_code": "1000",
        "country": "Tunisia",
        "can_access_all_analyses": false
    }
    """
    try:
        from password_utils import hash_password
        
        # Validate required fields
        required_fields = ['email', 'password', 'first_name', 'last_name', 'specialization']
        for field in required_fields:
            if field not in doctor_data or not doctor_data[field]:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Field '{field}' is required"
                )
        
        # Validate password strength
        password = doctor_data['password']
        if len(password) < 8:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Password must be at least 8 characters long"
            )
        
        # Check if email already exists
        existing_user = db.query(User).filter(User.email == doctor_data['email']).first()
        if existing_user:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"User with email {doctor_data['email']} already exists"
            )
        
        # Check if license number already exists (if provided)
        if doctor_data.get('license_number'):
            existing_license = db.query(User).filter(User.license_number == doctor_data['license_number']).first()
            if existing_license:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"License number {doctor_data['license_number']} already exists"
                )
        
        logging.info(f"Admin {current_user.email} creating new doctor: {doctor_data['email']}")
        
        # Create new doctor
        new_doctor = User(
            email=doctor_data['email'],
            role="doctor",
            first_name=doctor_data['first_name'],
            last_name=doctor_data['last_name'],
            specialization=doctor_data['specialization'],
            license_number=doctor_data.get('license_number'),
            phone=doctor_data.get('phone'),
            address_line1=doctor_data.get('address_line1'),
            address_line2=doctor_data.get('address_line2'),
            city=doctor_data.get('city'),
            state_province=doctor_data.get('state_province'),
            postal_code=doctor_data.get('postal_code'),
            country=doctor_data.get('country', 'Tunisia'),
            is_active=True,
            password_hash=hash_password(password),
            can_access_all_analyses=doctor_data.get('can_access_all_analyses', False)
        )
        
        db.add(new_doctor)
        db.commit()
        db.refresh(new_doctor)
        
        # Log the creation
        logging.warning(f"👨‍⚕️ DOCTOR CREATED: Admin {current_user.email} created doctor {new_doctor.email} (ID: {new_doctor.id})")
        
        return ApiResponse(
            success=True,
            data={
                "doctor_id": new_doctor.id,
                "email": new_doctor.email,
                "first_name": new_doctor.first_name,
                "last_name": new_doctor.last_name,
                "specialization": new_doctor.specialization,
                "license_number": new_doctor.license_number,
                "phone": new_doctor.phone,
                "address": {
                    "line1": new_doctor.address_line1,
                    "line2": new_doctor.address_line2,
                    "city": new_doctor.city,
                    "state_province": new_doctor.state_province,
                    "postal_code": new_doctor.postal_code,
                    "country": new_doctor.country
                },
                "can_access_all_analyses": new_doctor.can_access_all_analyses,
                "message": f"Doctor {new_doctor.first_name} {new_doctor.last_name} created successfully with password set"
            }
        )
        
    except HTTPException as http_exc:
        raise http_exc
    except Exception as e:
        logging.exception(f"Error creating doctor: {e}")
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create doctor: {str(e)}"
        )

# === Password Management Endpoints ===

@router.post("/admin/doctors/{doctor_id}/set-password", response_model=ApiResponse, summary="Set Doctor Password", description="Set or update a doctor's password (Admin+ only)")
async def set_doctor_password(
    doctor_id: int,
    password_data: dict,  # {"password": "new_password"}
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin())
):
    """
    Set or update a doctor's password.
    """
    try:
        from password_utils import hash_password
        
        if "password" not in password_data or not password_data["password"]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Password is required"
            )
        
        password = password_data["password"]
        
        # Validate password strength
        if len(password) < 8:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Password must be at least 8 characters long"
            )
        
        logging.info(f"Admin {current_user.email} setting password for doctor {doctor_id}")
        
        # Get the doctor
        doctor = db.query(User).filter(User.id == doctor_id, User.role == "doctor").first()
        
        if not doctor:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Doctor with ID {doctor_id} not found"
            )
        
        # Set the password
        doctor.password_hash = hash_password(password)
        
        # Log the password change
        logging.warning(f"🔐 PASSWORD SET: Admin {current_user.email} set password for doctor {doctor.email} (ID: {doctor_id})")
        
        db.commit()
        db.refresh(doctor)
        
        return ApiResponse(
            success=True,
            data={
                "doctor_id": doctor.id,
                "email": doctor.email,
                "message": f"Password set successfully for Dr. {doctor.email}",
                "password_set": True
            }
        )
        
    except HTTPException as http_exc:
        raise http_exc
    except Exception as e:
        logging.exception(f"Error setting doctor password: {e}")
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to set password: {str(e)}"
        )

@router.post("/super-admin/users/{user_id}/set-password", response_model=ApiResponse, summary="Set User Password", description="Set or update any user's password (Super Admin only)")
async def set_user_password(
    user_id: int,
    password_data: dict,  # {"password": "new_password"}
    db: Session = Depends(get_db),
    current_user: User = Depends(require_super_admin())
):
    """
    Set or update any user's password (Super Admin only).
    """
    try:
        from password_utils import hash_password
        
        if "password" not in password_data or not password_data["password"]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Password is required"
            )
        
        password = password_data["password"]
        
        # Validate password strength
        if len(password) < 8:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Password must be at least 8 characters long"
            )
        
        logging.info(f"Super Admin {current_user.email} setting password for user {user_id}")
        
        # Get the user
        user = db.query(User).filter(User.id == user_id).first()
        
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"User with ID {user_id} not found"
            )
        
        # Set the password
        user.password_hash = hash_password(password)
        
        # Log the password change
        logging.warning(f"🔐 PASSWORD SET: Super Admin {current_user.email} set password for {user.role} {user.email} (ID: {user_id})")
        
        db.commit()
        db.refresh(user)
        
        return ApiResponse(
            success=True,
            data={
                "user_id": user.id,
                "email": user.email,
                "role": user.role,
                "message": f"Password set successfully for {user.role} {user.email}",
                "password_set": True
            }
        )
        
    except HTTPException as http_exc:
        raise http_exc
    except Exception as e:
        logging.exception(f"Error setting user password: {e}")
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to set password: {str(e)}"
        )

@router.put("/admin/doctors/{doctor_id}/password", response_model=ApiResponse, summary="Update Doctor Password", description="Update/change a doctor's password (Admin+ only)")
async def update_doctor_password(
    doctor_id: int,
    password_data: dict,  # {"current_password": "old", "new_password": "new"} or just {"new_password": "new"} for admin override
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin())
):
    """
    Update a doctor's password. Admins can override without current password.
    """
    try:
        from password_utils import hash_password, verify_password
        
        if "new_password" not in password_data or not password_data["new_password"]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="New password is required"
            )
        
        new_password = password_data["new_password"]
        
        # Validate password strength
        if len(new_password) < 8:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Password must be at least 8 characters long"
            )
        
        logging.info(f"Admin {current_user.email} updating password for doctor {doctor_id}")
        
        # Debug: Check what user exists with this ID
        user_check = db.query(User).filter(User.id == doctor_id).first()
        if user_check:
            logging.warning(f"🔍 DEBUG: Found user {doctor_id}: email={user_check.email}, role='{user_check.role}', role_type={type(user_check.role)}")
        else:
            logging.warning(f"🔍 DEBUG: No user found with ID {doctor_id}")
        
        # Get the doctor
        doctor = db.query(User).filter(User.id == doctor_id, User.role == "doctor").first()
        
        if not doctor:
            # Extra debug info
            logging.warning(f"🔍 DEBUG: Doctor query failed for ID {doctor_id}")
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Doctor with ID {doctor_id} not found"
            )
        
        # For non-super admins, verify current password if provided
        if current_user.role != "super_admin" and "current_password" in password_data:
            if not verify_password(password_data["current_password"], doctor.password_hash):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Current password is incorrect"
                )
        
        # Update the password
        doctor.password_hash = hash_password(new_password)
        
        # Log the password change
        action_type = "ADMIN OVERRIDE" if "current_password" not in password_data else "PASSWORD CHANGE"
        logging.warning(f"🔐 {action_type}: {current_user.role} {current_user.email} updated password for doctor {doctor.email} (ID: {doctor_id})")
        
        db.commit()
        db.refresh(doctor)
        
        return ApiResponse(
            success=True,
            data={
                "doctor_id": doctor.id,
                "email": doctor.email,
                "message": f"Password updated successfully for Dr. {doctor.first_name} {doctor.last_name}",
                "updated_by": current_user.email,
                "update_type": action_type
            }
        )
        
    except HTTPException as http_exc:
        raise http_exc
    except Exception as e:
        logging.exception(f"Error updating doctor password: {e}")
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update password: {str(e)}"
        )

@router.put("/super-admin/users/{user_id}/password", response_model=ApiResponse, summary="Update Any User Password", description="Update/change any user's password (Super Admin only)")
async def update_user_password(
    user_id: int,
    password_data: dict,  # {"new_password": "new_password"}
    db: Session = Depends(get_db),
    current_user: User = Depends(require_super_admin())
):
    """
    Update any user's password (Super Admin override - no current password required).
    """
    try:
        from password_utils import hash_password
        
        if "new_password" not in password_data or not password_data["new_password"]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="New password is required"
            )
        
        new_password = password_data["new_password"]
        
        # Validate password strength
        if len(new_password) < 8:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Password must be at least 8 characters long"
            )
        
        logging.info(f"Super Admin {current_user.email} updating password for user {user_id}")
        
        # Get the user
        user = db.query(User).filter(User.id == user_id).first()
        
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"User with ID {user_id} not found"
            )
        
        # Update the password
        user.password_hash = hash_password(new_password)
        
        # Log the password change
        logging.warning(f"🔐 SUPER ADMIN OVERRIDE: {current_user.email} updated password for {user.role} {user.email} (ID: {user_id})")
        
        db.commit()
        db.refresh(user)
        
        return ApiResponse(
            success=True,
            data={
                "user_id": user.id,
                "email": user.email,
                "role": user.role,
                "message": f"Password updated successfully for {user.role} {user.first_name or user.email}",
                "updated_by": current_user.email,
                "update_type": "SUPER ADMIN OVERRIDE"
            }
        )
        
    except HTTPException as http_exc:
        raise http_exc
    except Exception as e:
        logging.exception(f"Error updating user password: {e}")
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update password: {str(e)}"
        )

@router.put("/doctor/password", response_model=ApiResponse, summary="Change Own Password", description="Allow doctors to change their own password")
async def change_own_password(
    password_data: dict,  # {"current_password": "old", "new_password": "new"}
    db: Session = Depends(get_db),
    current_user: User = Depends(require_doctor_or_admin())
):
    """
    Allow doctors to change their own password.
    Requires current password for authentication.
    """
    from password_utils import verify_password, hash_password, is_password_set
    
    try:
        current_password = password_data.get('current_password')
        new_password = password_data.get('new_password')
        
        if not current_password or not new_password:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Both current_password and new_password are required"
            )
        
        # Validate new password length
        if len(new_password) < 8:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="New password must be at least 8 characters long"
            )
        
        # Verify current password
        if not is_password_set(current_user) or not verify_password(current_password, current_user.password_hash):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Current password is incorrect"
            )
        
        # Update password
        current_user.password_hash = hash_password(new_password)
        db.commit()
        
        logging.warning(f"🔐 SELF PASSWORD CHANGE: Dr. {current_user.email} (ID: {current_user.id}) changed their own password")
        
        return ApiResponse(
            success=True,
            message="Password updated successfully",
            data={"user_id": current_user.id, "updated_at": datetime.now().isoformat()}
        )
        
    except HTTPException as http_exc:
        raise http_exc
    except Exception as e:
        logging.exception(f"Error changing own password: {e}")
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to change password: {str(e)}"
        )

# === Enhanced Super Admin Features ===

@router.post("/super-admin/doctors/bulk-permissions", response_model=ApiResponse, summary="Bulk Update Doctor Permissions", description="Update permissions for multiple doctors at once (Super Admin only)")
async def bulk_update_doctor_permissions(
    operations: List[dict],  # [{"doctor_id": 1, "can_access_all_analyses": True}, ...]
    db: Session = Depends(get_db),
    current_user: User = Depends(require_super_admin())
):
    """
    Bulk update doctor permissions. Super Admin exclusive feature.
    """
    try:
        logging.info(f"Super Admin {current_user.email} performing bulk permission update for {len(operations)} doctors")
        
        updated_doctors = []
        errors = []
        
        for operation in operations:
            try:
                doctor_id = operation.get("doctor_id")
                can_access_all = operation.get("can_access_all_analyses")
                
                if doctor_id is None or can_access_all is None:
                    errors.append(f"Invalid operation: {operation}")
                    continue
                
                doctor = db.query(User).filter(User.id == doctor_id, User.role == "doctor").first()
                
                if not doctor:
                    errors.append(f"Doctor ID {doctor_id} not found")
                    continue
                
                old_permission = doctor.can_access_all_analyses
                doctor.can_access_all_analyses = can_access_all
                
                updated_doctors.append({
                    "doctor_id": doctor_id,
                    "email": doctor.email,
                    "old_permission": old_permission,
                    "new_permission": can_access_all
                })
                
                action = "GRANTED" if can_access_all else "REVOKED"
                logging.warning(f"🔐 BULK PERMISSION: Super Admin {current_user.email} {action} all-access for Dr. {doctor.email}")
                
            except Exception as op_error:
                errors.append(f"Error processing doctor_id {operation.get('doctor_id', 'unknown')}: {str(op_error)}")
        
        db.commit()
        
        return ApiResponse(
            success=True,
            data={
                "updated_count": len(updated_doctors),
                "error_count": len(errors),
                "updated_doctors": updated_doctors,
                "errors": errors,
                "message": f"Bulk update completed: {len(updated_doctors)} doctors updated, {len(errors)} errors"
            }
        )
        
    except Exception as e:
        logging.exception(f"Error in bulk permission update: {e}")
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Bulk permission update failed: {str(e)}"
        )

@router.post("/super-admin/users/bulk-actions", response_model=ApiResponse, summary="Bulk User Actions", description="Perform bulk actions on users (Super Admin only)")
async def bulk_user_actions(
    action: str,  # "activate", "deactivate", "delete", "change_role"
    user_ids: List[int],
    new_role: Optional[str] = None,  # Required for change_role action
    db: Session = Depends(get_db),
    current_user: User = Depends(require_super_admin())
):
    """
    Perform bulk actions on multiple users. Super Admin exclusive feature.
    """
    try:
        logging.warning(f"🚨 BULK ACTION: Super Admin {current_user.email} performing '{action}' on {len(user_ids)} users")
        
        valid_actions = ["activate", "deactivate", "delete", "change_role"]
        if action not in valid_actions:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid action. Must be one of: {', '.join(valid_actions)}"
            )
        
        if action == "change_role" and not new_role:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="new_role parameter is required for change_role action"
            )
        
        processed_users = []
        errors = []
        
        for user_id in user_ids:
            try:
                user = db.query(User).filter(User.id == user_id).first()
                
                if not user:
                    errors.append(f"User ID {user_id} not found")
                    continue
                
                old_status = {
                    "email": user.email,
                    "role": user.role,
                    "is_active": user.is_active
                }
                
                if action == "activate":
                    user.is_active = True
                elif action == "deactivate":
                    user.is_active = False
                elif action == "delete":
                    # Don't delete super admins or current user
                    if user.role == "super_admin":
                        errors.append(f"Cannot delete super admin: {user.email}")
                        continue
                    if user.id == current_user.id:
                        errors.append(f"Cannot delete yourself: {user.email}")
                        continue
                    db.delete(user)
                    processed_users.append({
                        "user_id": user_id,
                        "action": "deleted",
                        "email": user.email,
                        "old_status": old_status
                    })
                    continue
                elif action == "change_role":
                    valid_roles = ["super_admin", "admin", "doctor", "user"]
                    if new_role not in valid_roles:
                        errors.append(f"Invalid role '{new_role}' for user {user.email}")
                        continue
                    user.role = new_role
                
                processed_users.append({
                    "user_id": user_id,
                    "action": action,
                    "email": user.email,
                    "old_status": old_status,
                    "new_status": {
                        "role": user.role,
                        "is_active": user.is_active
                    }
                })
                
            except Exception as user_error:
                errors.append(f"Error processing user {user_id}: {str(user_error)}")
        
        db.commit()
        
        return ApiResponse(
            success=True,
            data={
                "action": action,
                "processed_count": len(processed_users),
                "error_count": len(errors),
                "processed_users": processed_users,
                "errors": errors,
                "message": f"Bulk {action} completed: {len(processed_users)} users processed, {len(errors)} errors"
            }
        )
        
    except HTTPException as http_exc:
        raise http_exc
    except Exception as e:
        logging.exception(f"Error in bulk user actions: {e}")
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Bulk user action failed: {str(e)}"
        )

@router.get("/super-admin/analytics", response_model=ApiResponse, summary="Advanced Analytics", description="Get comprehensive system analytics (Super Admin only)")
async def get_advanced_analytics(
    days: int = 30,  # Analytics period in days
    db: Session = Depends(get_db),
    current_user: User = Depends(require_super_admin())
):
    """
    Get advanced system analytics and insights. Super Admin exclusive feature.
    """
    try:
        logging.info(f"Super Admin {current_user.email} requesting advanced analytics for {days} days")
        
        from datetime import datetime, timedelta
        from sqlalchemy import func, cast, Date
        
        end_date = datetime.utcnow()
        start_date = end_date - timedelta(days=days)
        
        # User analytics
        total_users = db.query(User).count()
        new_users_period = db.query(User).filter(User.created_at >= start_date).count()
        active_users_period = db.query(User).filter(
            User.last_login >= start_date,
            User.is_active == True
        ).count()
        
        # Role distribution
        role_stats = db.query(
            User.role,
            func.count(User.id).label('count')
        ).group_by(User.role).all()
        
        # Analysis analytics
        total_analyses = db.query(AnalysisResult).count()
        analyses_period = db.query(AnalysisResult).filter(
            AnalysisResult.created_at >= start_date
        ).count()
        
        # Daily analysis trend
        daily_analyses = db.query(
            cast(AnalysisResult.created_at, Date).label('date'),
            func.count(AnalysisResult.id).label('count')
        ).filter(
            AnalysisResult.created_at >= start_date
        ).group_by(cast(AnalysisResult.created_at, Date)).all()
        
        # Doctor review analytics
        total_reviews = db.query(DoctorCaseReview).count()
        reviews_period = db.query(DoctorCaseReview).filter(
            DoctorCaseReview.reviewed_at >= start_date
        ).count()
        
        # Top reviewing doctors
        top_reviewers = db.query(
            User.email,
            User.first_name,
            User.last_name,
            func.count(DoctorCaseReview.id).label('review_count')
        ).join(
            DoctorCaseReview, User.id == DoctorCaseReview.doctor_id
        ).filter(
            DoctorCaseReview.reviewed_at >= start_date
        ).group_by(User.id, User.email, User.first_name, User.last_name).order_by(
            func.count(DoctorCaseReview.id).desc()
        ).limit(10).all()
        
        # System performance metrics
        import psutil
        cpu_percent = psutil.cpu_percent(interval=1)
        memory = psutil.virtual_memory()
        disk = psutil.disk_usage('/')
        
        analytics_data = {
            "period_days": days,
            "start_date": start_date.isoformat(),
            "end_date": end_date.isoformat(),
            
            "user_analytics": {
                "total_users": total_users,
                "new_users_period": new_users_period,
                "active_users_period": active_users_period,
                "growth_rate": round((new_users_period / max(total_users - new_users_period, 1)) * 100, 2),
                "activity_rate": round((active_users_period / max(total_users, 1)) * 100, 2),
                "role_distribution": [{"role": role, "count": count} for role, count in role_stats]
            },
            
            "analysis_analytics": {
                "total_analyses": total_analyses,
                "analyses_period": analyses_period,
                "avg_daily_analyses": round(analyses_period / max(days, 1), 2),
                "daily_trend": [{"date": date.isoformat(), "count": count} for date, count in daily_analyses]
            },
            
            "review_analytics": {
                "total_reviews": total_reviews,
                "reviews_period": reviews_period,
                "review_rate": round((reviews_period / max(analyses_period, 1)) * 100, 2),
                "top_reviewers": [
                    {
                        "email": email,
                        "name": f"{first_name} {last_name}".strip() if first_name and last_name else email,
                        "review_count": review_count
                    }
                    for email, first_name, last_name, review_count in top_reviewers
                ]
            },
            
            "system_performance": {
                "cpu_percent": cpu_percent,
                "memory_percent": memory.percent,
                "memory_available_gb": round(memory.available / (1024**3), 2),
                "disk_percent": disk.percent,
                "disk_free_gb": round(disk.free / (1024**3), 2)
            }
        }
        
        return ApiResponse(success=True, data=analytics_data)
        
    except Exception as e:
        logging.exception(f"Error getting advanced analytics: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get analytics: {str(e)}"
        )

@router.post("/super-admin/system/maintenance", response_model=ApiResponse, summary="System Maintenance", description="Perform system maintenance tasks (Super Admin only)")
async def system_maintenance(
    action: str,  # "clear_cache", "cleanup_logs", "optimize_db", "backup_db"
    db: Session = Depends(get_db),
    current_user: User = Depends(require_super_admin())
):
    """
    Perform system maintenance tasks. Super Admin exclusive feature.
    """
    try:
        logging.warning(f"🔧 MAINTENANCE: Super Admin {current_user.email} performing '{action}' maintenance")
        
        valid_actions = ["clear_cache", "cleanup_logs", "optimize_db", "backup_db", "health_check"]
        if action not in valid_actions:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid action. Must be one of: {', '.join(valid_actions)}"
            )
        
        result = {}
        
        if action == "clear_cache":
            # Clear Redis cache
            try:
                import cache_service
                cache_service.clear_all_cache()
                result = {"message": "All cache cleared successfully", "status": "success"}
            except Exception as cache_error:
                result = {"message": f"Cache clear failed: {str(cache_error)}", "status": "error"}
        
        elif action == "cleanup_logs":
            # Clean up old log files and debug responses
            try:
                import os
                import glob
                
                files_cleaned = 0
                total_size_cleaned = 0
                cleanup_details = []
                
                # Define directories to clean
                cleanup_dirs = [
                    ("debug_responses", "debug_responses/*.txt"),
                    ("backend_debug_responses", "backend/debug_responses/*.txt"),
                    ("temp_files", "temp/*.tmp"),
                    ("upload_temp", "uploads/temp/*"),
                ]
                
                # Keep files newer than 7 days
                cutoff_date = datetime.now() - timedelta(days=7)
                
                for dir_name, pattern in cleanup_dirs:
                    try:
                        files = glob.glob(pattern)
                        dir_files_cleaned = 0
                        dir_size_cleaned = 0
                        
                        for file_path in files:
                            try:
                                file_stat = os.stat(file_path)
                                file_date = datetime.fromtimestamp(file_stat.st_mtime)
                                
                                if file_date < cutoff_date:
                                    file_size = file_stat.st_size
                                    os.remove(file_path)
                                    files_cleaned += 1
                                    dir_files_cleaned += 1
                                    total_size_cleaned += file_size
                                    dir_size_cleaned += file_size
                            except Exception as file_error:
                                logging.warning(f"Could not clean file {file_path}: {file_error}")
                        
                        if dir_files_cleaned > 0:
                            cleanup_details.append({
                                "directory": dir_name,
                                "files_cleaned": dir_files_cleaned,
                                "size_cleaned_mb": round(dir_size_cleaned / (1024*1024), 2)
                            })
                    except Exception as dir_error:
                        logging.warning(f"Could not clean directory {dir_name}: {dir_error}")
                
                result = {
                    "message": f"Log cleanup completed successfully",
                    "status": "success",
                    "files_cleaned": files_cleaned,
                    "total_size_cleaned_mb": round(total_size_cleaned / (1024*1024), 2),
                    "cleanup_details": cleanup_details,
                    "retention_days": 7
                }
            except Exception as cleanup_error:
                result = {"message": f"Log cleanup failed: {str(cleanup_error)}", "status": "error"}
        
        elif action == "optimize_db":
            # Database optimization
            try:
                # Run VACUUM and ANALYZE on PostgreSQL
                db.execute(text("VACUUM ANALYZE;"))
                db.commit()
                result = {"message": "Database optimization completed", "status": "success"}
            except Exception as db_error:
                result = {"message": f"Database optimization failed: {str(db_error)}", "status": "error"}
        
        elif action == "backup_db":
            # Database backup (placeholder - would integrate with your backup system)
            result = {
                "message": "Database backup initiated", 
                "status": "success",
                "backup_location": "Backup system integration required"
            }
        
        elif action == "health_check":
            # Comprehensive system health check
            try:
                import psutil
                import os
                health_status = {}
                issues = []
                warnings = []
                
                # 1. Database Health Check
                try:
                    db.execute(text("SELECT 1"))
                    health_status["database"] = {"status": "healthy", "message": "Database connection active"}
                except Exception as db_err:
                    health_status["database"] = {"status": "error", "message": f"Database error: {str(db_err)}"}
                    issues.append("Database connection failed")
                
                # 2. Redis Cache Health Check
                try:
                    import cache_service
                    if cache_service.cache_service.redis_available:
                        cache_service.cache_service.redis_client.ping()
                        health_status["redis"] = {"status": "healthy", "message": "Redis cache operational"}
                    else:
                        health_status["redis"] = {"status": "warning", "message": "Redis not available"}
                        warnings.append("Redis cache not available - performance may be impacted")
                except Exception as redis_err:
                    health_status["redis"] = {"status": "error", "message": f"Redis error: {str(redis_err)}"}
                    issues.append("Redis cache error")
                
                # 3. File System Health Check
                try:
                    disk_usage = psutil.disk_usage('.')
                    disk_percent = (disk_usage.used / disk_usage.total) * 100
                    
                    if disk_percent > 90:
                        health_status["disk_space"] = {"status": "error", "usage_percent": disk_percent, "message": "Critical: Disk space very low"}
                        issues.append(f"Disk space critical: {disk_percent:.1f}% used")
                    elif disk_percent > 80:
                        health_status["disk_space"] = {"status": "warning", "usage_percent": disk_percent, "message": "Warning: Disk space running low"}
                        warnings.append(f"Disk space warning: {disk_percent:.1f}% used")
                    else:
                        health_status["disk_space"] = {"status": "healthy", "usage_percent": disk_percent, "message": "Disk space adequate"}
                except Exception as disk_err:
                    health_status["disk_space"] = {"status": "error", "message": f"Disk check failed: {str(disk_err)}"}
                    issues.append("Disk space check failed")
                
                # 4. MedGemma Model Health Check
                try:
                    medgemma_path = "backend/MedGemma"
                    model_files = ["config.json", "tokenizer.json", "model.safetensors.index.json"]
                    missing_files = []
                    
                    for file in model_files:
                        if not os.path.exists(os.path.join(medgemma_path, file)):
                            missing_files.append(file)
                    
                    if missing_files:
                        health_status["medgemma"] = {"status": "warning", "message": f"Missing files: {', '.join(missing_files)}"}
                        warnings.append(f"MedGemma model files missing: {', '.join(missing_files)}")
                    else:
                        health_status["medgemma"] = {"status": "healthy", "message": "MedGemma model files present"}
                except Exception as model_err:
                    health_status["medgemma"] = {"status": "error", "message": f"Model check failed: {str(model_err)}"}
                    issues.append("MedGemma model check failed")
                
                # 5. Memory Health Check
                try:
                    memory = psutil.virtual_memory()
                    memory_percent = memory.percent
                    
                    if memory_percent > 90:
                        health_status["memory"] = {"status": "error", "usage_percent": memory_percent, "message": "Critical: Memory usage very high"}
                        issues.append(f"Memory usage critical: {memory_percent:.1f}%")
                    elif memory_percent > 80:
                        health_status["memory"] = {"status": "warning", "usage_percent": memory_percent, "message": "Warning: Memory usage high"}
                        warnings.append(f"Memory usage high: {memory_percent:.1f}%")
                    else:
                        health_status["memory"] = {"status": "healthy", "usage_percent": memory_percent, "message": "Memory usage normal"}
                except Exception as mem_err:
                    health_status["memory"] = {"status": "error", "message": f"Memory check failed: {str(mem_err)}"}
                    issues.append("Memory check failed")
                
                # 6. Debug Files Health Check
                try:
                    debug_dirs = ["debug_responses", "backend/debug_responses"]
                    total_debug_files = 0
                    total_debug_size = 0
                    
                    for debug_dir in debug_dirs:
                        if os.path.exists(debug_dir):
                            for file in os.listdir(debug_dir):
                                if file.endswith('.txt'):
                                    total_debug_files += 1
                                    total_debug_size += os.path.getsize(os.path.join(debug_dir, file))
                    
                    debug_size_mb = total_debug_size / (1024*1024)
                    
                    if total_debug_files > 100:
                        health_status["debug_files"] = {"status": "warning", "file_count": total_debug_files, "size_mb": debug_size_mb, "message": "Many debug files - consider cleanup"}
                        warnings.append(f"Many debug files ({total_debug_files}) - consider running log cleanup")
                    else:
                        health_status["debug_files"] = {"status": "healthy", "file_count": total_debug_files, "size_mb": debug_size_mb, "message": "Debug files manageable"}
                except Exception as debug_err:
                    health_status["debug_files"] = {"status": "error", "message": f"Debug files check failed: {str(debug_err)}"}
                    issues.append("Debug files check failed")
                
                # Overall Health Assessment
                overall_status = "healthy"
                if issues:
                    overall_status = "critical"
                elif warnings:
                    overall_status = "warning"
                
                result = {
                    "message": f"System health check completed",
                    "status": "success",
                    "overall_health": overall_status,
                    "components": health_status,
                    "critical_issues": issues,
                    "warnings": warnings,
                    "recommendations": []
                }
                
                # Add recommendations
                if issues or warnings:
                    result["recommendations"] = []
                    if any("disk" in issue.lower() for issue in issues):
                        result["recommendations"].append("Run log cleanup to free disk space")
                    if any("memory" in issue.lower() for issue in issues):
                        result["recommendations"].append("Restart application to free memory")
                    if any("debug" in warning.lower() for warning in warnings):
                        result["recommendations"].append("Run log cleanup to remove old debug files")
                    if any("redis" in warning.lower() for warning in warnings):
                        result["recommendations"].append("Check Redis server status and restart if needed")
                
            except Exception as health_err:
                result = {"message": f"Health check failed: {str(health_err)}", "status": "error"}
        
        return ApiResponse(
            success=True,
            data={
                "action": action,
                "timestamp": datetime.utcnow().isoformat(),
                "performed_by": current_user.email,
                "result": result
            }
        )
        
    except HTTPException as http_exc:
        raise http_exc
    except Exception as e:
        logging.exception(f"Error in system maintenance: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"System maintenance failed: {str(e)}"
        )

@router.get("/super-admin/debug-files", response_model=ApiResponse, summary="List Debug Files", description="List all debug files available (Super Admin only)")
async def list_debug_files(current_user: dict = Depends(require_super_admin)):
    """List all debug files in the debug_responses directory."""
    try:
        import os
        import glob
        from datetime import datetime
        
        debug_dir = "debug_responses"
        if not os.path.exists(debug_dir):
            return ApiResponse(
                success=True,
                message="Debug directory not found",
                data={"files": []}
            )
        
        # Get all debug files
        debug_files = []
        for file_path in glob.glob(os.path.join(debug_dir, "*.txt")):
            file_name = os.path.basename(file_path)
            file_stat = os.stat(file_path)
            file_size = file_stat.st_size
            file_modified = datetime.fromtimestamp(file_stat.st_mtime).isoformat()
            
            # Parse filename to extract info
            parts = file_name.replace('.txt', '').split('_')
            if len(parts) >= 4:
                date_str = parts[0]
                time_str = parts[1] 
                response_type = '_'.join(parts[3:])  # diagnosis, treatment, chatbot
                
                debug_files.append({
                    "filename": file_name,
                    "date": date_str,
                    "time": time_str,
                    "type": response_type,
                    "size": file_size,
                    "modified": file_modified,
                    "display_name": f"{date_str} {time_str} - {response_type.replace('_', ' ').title()}"
                })
        
        # Sort by date/time descending (newest first)
        debug_files.sort(key=lambda x: f"{x['date']}_{x['time']}", reverse=True)
        
        return ApiResponse(
            success=True,
            message=f"Found {len(debug_files)} debug files",
            data={"files": debug_files}
        )
        
    except Exception as e:
        logging.exception(f"Failed to list debug files: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to list debug files: {str(e)}")

@router.get("/super-admin/debug-files/{filename}", response_model=ApiResponse, summary="Get Debug File Content", description="Retrieve content of a specific debug file (Super Admin only)")
async def get_debug_file_content(
    filename: str,
    current_user: dict = Depends(require_super_admin)
):
    """Get the content of a specific debug file."""
    try:
        import os
        import re
        
        # Sanitize filename to prevent directory traversal
        safe_filename = re.sub(r'[^a-zA-Z0-9_\-\.]', '', filename)
        if not safe_filename.endswith('.txt'):
            raise HTTPException(status_code=400, detail="Invalid file type")
        
        debug_dir = "debug_responses"
        file_path = os.path.join(debug_dir, safe_filename)
        
        if not os.path.exists(file_path):
            raise HTTPException(status_code=404, detail="Debug file not found")
        
        # Read file content
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Get file info
        file_stat = os.stat(file_path)
        from datetime import datetime
        
        return ApiResponse(
            success=True,
            message="Debug file retrieved successfully",
            data={
                "filename": safe_filename,
                "content": content,
                "size": file_stat.st_size,
                "modified": datetime.fromtimestamp(file_stat.st_mtime).isoformat()
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logging.exception(f"Failed to read debug file {filename}: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to read debug file: {str(e)}")

@router.delete("/super-admin/debug-files/{filename}", response_model=ApiResponse, summary="Delete Debug File", description="Delete a specific debug file (Super Admin only)")
async def delete_debug_file(
    filename: str,
    current_user: dict = Depends(require_super_admin)
):
    """Delete a specific debug file."""
    try:
        import os
        import re
        
        # Sanitize filename to prevent directory traversal
        safe_filename = re.sub(r'[^a-zA-Z0-9_\-\.]', '', filename)
        if not safe_filename.endswith('.txt'):
            raise HTTPException(status_code=400, detail="Invalid file type")
        
        debug_dir = "debug_responses"
        file_path = os.path.join(debug_dir, safe_filename)
        
        if not os.path.exists(file_path):
            raise HTTPException(status_code=404, detail="Debug file not found")
        
        # Delete the file
        os.remove(file_path)
        
        return ApiResponse(
            success=True,
            message=f"Debug file {safe_filename} deleted successfully",
            data={"deleted_file": safe_filename}
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logging.exception(f"Failed to delete debug file {filename}: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to delete debug file: {str(e)}")

@router.post("/super-admin/debug-files/cleanup", response_model=ApiResponse, summary="Cleanup Old Debug Files", description="Delete debug files older than specified days (Super Admin only)")
async def cleanup_debug_files(
    request: Dict[str, Any],
    current_user: dict = Depends(require_super_admin)
):
    """Delete debug files older than specified number of days."""
    try:
        import os
        import glob
        from datetime import datetime, timedelta
        
        days = request.get("days", 7)  # Default to 7 days
        if not isinstance(days, int) or days < 1:
            raise HTTPException(status_code=400, detail="Days must be a positive integer")
        
        debug_dir = "debug_responses"
        if not os.path.exists(debug_dir):
            return ApiResponse(
                success=True,
                message="Debug directory not found",
                data={"deleted_files": [], "deleted_count": 0}
            )
        
        cutoff_date = datetime.now() - timedelta(days=days)
        deleted_files = []
        
        # Get all debug files
        for file_path in glob.glob(os.path.join(debug_dir, "*.txt")):
            file_stat = os.stat(file_path)
            file_modified = datetime.fromtimestamp(file_stat.st_mtime)
            
            if file_modified < cutoff_date:
                file_name = os.path.basename(file_path)
                os.remove(file_path)
                deleted_files.append({
                    "filename": file_name,
                    "modified": file_modified.isoformat(),
                    "size": file_stat.st_size
                })
        
        return ApiResponse(
            success=True,
            message=f"Cleaned up {len(deleted_files)} debug files older than {days} days",
            data={
                "deleted_files": deleted_files,
                "deleted_count": len(deleted_files),
                "cutoff_date": cutoff_date.isoformat()
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logging.exception(f"Failed to cleanup debug files: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to cleanup debug files: {str(e)}")

# === PRE-ANALYSIS ENDPOINTS ===

@router.post("/pre-analysis/submit-answers")
async def submit_static_answers(request: StaticAnswersRequest):
    """
    Submit static answers and create a pre-analysis session.
    This step ONLY saves the answers; it does NOT perform any AI analysis.
    """
    try:
        from pre_analysis_logic import PreAnalysisManager
        logging.info(f"📝 PRE-ANALYSIS - Saving answers for session: {request.session_id}")
        
        # Create a diagnostic session and save the answers.
        created_session_id = PreAnalysisManager.create_diagnostic_session(
            answers=request.answers,
            user_id=request.user_id,
            session_id=request.session_id
        )

        if not created_session_id:
            logging.error(f"❌ PRE-ANALYSIS - Failed to create/cache diagnostic session: {request.session_id}")
            raise HTTPException(status_code=500, detail="Failed to store diagnostic session. Please try again.")

        logging.info(f"✅ PRE-ANALYSIS - Session {created_session_id} created and cached successfully.")
        
        # Return a simple success response. The frontend will now proceed to image capture.
        return {
            "success": True,
            "session_id": created_session_id,
            "message": "Answers saved successfully. Proceed to image capture."
        }

    except Exception as e:
        logging.error(f"❌ PRE-ANALYSIS - Failed to submit answers: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to process static answers: {str(e)}")

@router.post("/analyze", response_model=ApiResponse, summary="Analyze Skin Image", description="Performs a comprehensive skin analysis on the provided image.")
async def analyze_skin_endpoint(request: SkinAnalysisRequest, db: Session = Depends(get_db)):
    """
    The main endpoint for skin analysis. It decodes the image,
    runs the ML models, and returns the analysis results.
    """
    try:
        print(f"🚀🚀🚀 ANALYZE ENDPOINT CALLED - User ID: {request.userId}, Session ID: {request.session_id}")
        from analysis_logic import perform_skin_analysis # <-- ADDED
        print(f"📊 ENDPOINT: About to call perform_skin_analysis")
        
        # Decode the image from base64
        image_data_bytes = decode_base64_image(request.image)
        
        # Await the enhanced analysis result
        analysis_result: EnhancedAnalysisResult = await perform_skin_analysis(
            request=request, 
            image_data_bytes=image_data_bytes
        )
        
        # Save the comprehensive result to the database
        # Note: Treatment will be saved later after final diagnosis through chatbot interaction
        db_result = AnalysisResult(
            user_id=request.userId,
            patient_id=getattr(request, 'patient_id', None),  # NEW: Link analysis to patient if provided
            original_image=request.image,
            summary=analysis_result.summary,
            face_detected=analysis_result.faceDetected,
            skin_tone=analysis_result.skinTone,
            conditions=analysis_result.model_dump(include={'conditions'}).get('conditions', []),
            recommended_products=analysis_result.model_dump(include={'recommendedProducts'}).get('recommendedProducts', []),
            medgemma_diagnosis=analysis_result.model_dump(include={'medgemma_diagnosis'}).get('medgemma_diagnosis'),
            medgemma_treatment=None  # Treatment will be generated after final diagnosis
        )
        
        db.add(db_result)
        db.commit()
        db.refresh(db_result)
        
        # ✅ CRITICAL FIX: Initialize the chatbot session AFTER the analysis_id is created
        if analysis_result.chatbot_questions and analysis_result.chatbot_questions.get("available"):
            try:
                from analysis_logic import initialize_chatbot_session
                from PIL import Image
                import io

                image_pil = Image.open(io.BytesIO(image_data_bytes))
                
                # This function will handle migration and session creation with the correct analysis_id
                chatbot_session_id = await initialize_chatbot_session(
                    session_id=request.session_id,
                    analysis_id=db_result.id,
                    image=image_pil,
                    initial_diagnosis=analysis_result.medgemma_diagnosis.model_dump() if analysis_result.medgemma_diagnosis else {},
                    static_context=request.static_context,
                    user_id=request.userId,
                    analysis_result_obj=analysis_result  # ✅ ADDED: Pass the result object
                )
                
                # Update the analysis_result with the correct, verified session_id
                if chatbot_session_id:
                    analysis_result.chatbot_questions["session_id"] = chatbot_session_id
                    logging.info(f"✅ Chatbot session initialized and linked successfully: {chatbot_session_id}")
                else:
                    logging.error(f"❌ Failed to initialize chatbot session for analysis_id {db_result.id}")
                    analysis_result.chatbot_questions["available"] = False
                    analysis_result.chatbot_questions["error"] = "Failed to initialize interactive session."

            except Exception as e:
                logging.error(f"❌ Error during chatbot initialization: {e}")
                if analysis_result.chatbot_questions:
                    analysis_result.chatbot_questions["available"] = False
                    analysis_result.chatbot_questions["error"] = "Error setting up interactive session."
        
        # ✅ SESSION HISTORY: Save session start with static questions if available
        if request.session_id and request.static_context and 'answers' in request.static_context:
            try:
                from session_bridge import SessionBridge
                
                # Extract doctor ID from request
                doctor_id = None
                if request.userId:
                    try:
                        doctor_id = int(request.userId)
                    except (ValueError, TypeError):
                        doctor_id = None
                
                # Save session start with static questions
                static_answers = request.static_context['answers']
                session_saved = SessionBridge.save_session_analysis_start(
                    request.session_id, 
                    static_answers, 
                    db_result.id,
                    doctor_id
                )
                
                if session_saved:
                    print(f"✅ SESSION HISTORY - Saved session start with {len(static_answers)} static answers")
                    
                    # Update with image capture step
                    SessionBridge.update_session_image_capture(
                        request.session_id, 
                        analysis_result.faceDetected
                    )
                    print(f"✅ SESSION HISTORY - Updated image capture for session {request.session_id}")
                    
            except Exception as session_error:
                print(f"❌ SESSION HISTORY - Error saving session: {session_error}")
                # Don't fail the analysis if session saving fails
        
        # ✅ REMOVED: Redundant session update - already handled in initialize_chatbot_session
        
        print(f"Analysis successful for user {request.userId}, saved as result ID {db_result.id}")
        
        return ApiResponse(
            success=True,
            data=analysis_result,
            analysis_id=db_result.id
        )
        
    except RuntimeError as e:
        logging.error(f"Analysis runtime error: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    except Exception as e:
        logging.exception(f"An unexpected error occurred during analysis: {e}")
        raise HTTPException(status_code=500, detail="An unexpected error occurred.")

@router.post("/chatbot/start", summary="Start Interactive Diagnosis", description="Starts a new interactive chatbot session for a given analysis.")
async def start_chatbot_session(analysis_id: int = Body(..., embed=True), db: Session = Depends(get_db)):
    """
    Starts an interactive diagnosis session based on an initial analysis.
    This creates a chatbot session and returns the first set of questions.
    """
    try:
        from chatbot_pipeline import start_interactive_diagnosis # <-- ADDED
        return await start_interactive_diagnosis(analysis_id, db)
    except HTTPException as e:
        # Re-raise HTTP exceptions to maintain status codes
        raise HTTPException(status_code=500, detail=f"Failed to start chatbot session: {str(e)}")

# ✅ REMOVED: Duplicate continue endpoint - using the main one at line 641

# Add this at the end with other endpoints