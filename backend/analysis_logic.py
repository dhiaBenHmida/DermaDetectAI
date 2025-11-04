import time
import random
import numpy as np
import cv2
import io
from PIL import Image
from typing import List, Dict, Optional, Any, Tuple
import logging
import json # Added for json.dumps

# --- Project Imports ---
from schemas import (
    SkinAnalysisRequest, SkinCondition, RecommendedProduct, 
    HeatmapData, FaceMeshPoint, EnhancedAnalysisResult,
    MedGemmaInitialAssessment, MedGemmaDiagnosis, MedGemmaTreatment
)
from image_processing import preprocess_image_for_facemesh
from feature_extraction import (
    extract_features_with_facemesh, 
    prepare_embedding_for_classifier
)
from ml_models import (
    predict_combined_conditions_full, 
    get_foundation_model_embedding as ml_get_foundation_model_embedding
)
from skin_tone_analysis import analyze_skin_tone_from_bytes
# Import MedGemma pipeline functions
# from medgemma_pipeline import run_medgemma_analysis # <-- MOVE
# from chatbot_pipeline import start_interactive_diagnosis # <-- MOVE
from session_utils import generate_temp_session_id

# --- LABEL REFINEMENT SYSTEM ---

def evaluate_foundational_confidence(conditions_dict: Dict[str, float]) -> Tuple[bool, float, str]:
    """
    Evaluates the confidence of foundational model predictions to determine
    if AI label refinement should be applied.
    
    STRATEGY: Foundation model is unreliable - require very high confidence for hints.
    Always prioritize MedGemma analysis. Only trust foundation model at very high certainty.
    
    Returns:
        (should_use_medgemma_primary, max_confidence, reason)
    """
    if not conditions_dict:
        return True, 0.0, "No foundation model results - MedGemma will analyze directly"
    
    max_confidence = max(conditions_dict.values())
    
    # Foundation model is unreliable - require very high confidence thresholds
    # Always run MedGemma as primary, foundation only provides hints at very high confidence
    
    if max_confidence >= 0.90:
        # Very high confidence (90%+) - foundation model is very sure, provide strong hints
        return True, max_confidence, f"Very high foundation confidence ({max_confidence:.1%}) - MedGemma primary with strong hints"
    
    elif max_confidence >= 0.75:
        # High confidence (75-90%) - foundation model is confident, provide moderate hints
        return True, max_confidence, f"High foundation confidence ({max_confidence:.1%}) - MedGemma primary with moderate hints"
    
    elif max_confidence >= 0.50:
        # Medium confidence (50-75%) - foundation model is somewhat sure, provide weak hints
        return True, max_confidence, f"Medium foundation confidence ({max_confidence:.1%}) - MedGemma primary with weak hints"
    
    else:
        # Low confidence (<50%) - foundation model unreliable, bypass completely
        return True, max_confidence, f"Low foundation confidence ({max_confidence:.1%}) - bypassing unreliable foundation, pure MedGemma analysis"

async def refine_diagnostic_labels(
    medgemma_diagnosis: Dict[str, Any],
    foundational_conditions: Dict[str, float],
    max_foundational_confidence: float
) -> Tuple[List[SkinCondition], str]:
    """
    Refines diagnostic labels using AI analysis while maintaining safety guardrails.
    
    Returns:
        (refined_conditions_list, refinement_reason)
    """
    if not medgemma_diagnosis or 'error' in medgemma_diagnosis:
        # Fallback to foundational results
        logging.warning("AI diagnosis failed, using foundational model results")
        return format_foundational_conditions(foundational_conditions), "AI diagnosis unavailable - using foundational model"
    
    # Extract AI diagnosis
    primary_diagnosis_obj = medgemma_diagnosis.get('primary_diagnosis', {})
    ai_condition = primary_diagnosis_obj.get('condition', '')
    ai_confidence_str = primary_diagnosis_obj.get('confidence', '0%')
    ai_reasoning = primary_diagnosis_obj.get('reasoning', '')
    
    # Parse AI confidence (convert percentage string to float)
    try:
        ai_confidence = float(ai_confidence_str.replace('%', '').replace('High', '85').replace('Medium', '65').replace('Low', '35')) / 100
    except:
        ai_confidence = 0.5  # Default if parsing fails
    
    refined_conditions = []
    
    # Decision logic for label refinement
    if max_foundational_confidence >= 0.85:
        # High foundational confidence - enhance with AI details
        foundational_condition = max(foundational_conditions.items(), key=lambda x: x[1])
        refined_condition = enhance_foundational_label(
            foundational_condition[0], 
            foundational_condition[1],
            ai_condition, 
            ai_reasoning
        )
        refined_conditions.append(refined_condition)
        refinement_reason = f"Enhanced foundational diagnosis '{foundational_condition[0]}' with AI insights"
        
    elif ai_confidence >= 0.70:
        # High AI confidence - use AI diagnosis as primary
        ai_condition_refined = create_ai_diagnosis(
            ai_condition, 
            ai_confidence, 
            ai_reasoning,
            confidence_flag="AI_GENERATED_HIGH_CONFIDENCE"
        )
        refined_conditions.append(ai_condition_refined)
        
        # Add foundational as differential if significantly different
        top_foundational = max(foundational_conditions.items(), key=lambda x: x[1])
        if not is_similar_diagnosis(ai_condition, top_foundational[0]):
            differential = create_differential_diagnosis(top_foundational[0], top_foundational[1])
            refined_conditions.append(differential)
        
        refinement_reason = f"AI primary diagnosis: '{ai_condition}' (confidence: {ai_confidence:.1%})"
        
    else:
        # Lower confidence - create combination approach
        # Primary: Best available (AI or foundational)
        if ai_confidence > max_foundational_confidence:
            primary = create_ai_diagnosis(
                ai_condition, 
                ai_confidence, 
                ai_reasoning,
                confidence_flag="AI_GENERATED_MODERATE_CONFIDENCE"
            )
        else:
            top_foundational = max(foundational_conditions.items(), key=lambda x: x[1])
            primary = enhance_foundational_label(
                top_foundational[0], 
                top_foundational[1],
                ai_condition, 
                ai_reasoning
            )
        
        refined_conditions.append(primary)
        
        # Add other significant possibilities as differentials
        for condition, prob in foundational_conditions.items():
            if prob >= 0.3 and not is_similar_diagnosis(condition, primary.name):
                differential = create_differential_diagnosis(condition, prob)
                refined_conditions.append(differential)
        
        refinement_reason = f"Combined analysis: AI and foundational differentials"
    
    # Ensure we have at least one condition
    if not refined_conditions:
        fallback = create_ai_diagnosis(
            ai_condition if ai_condition else "Unspecified Skin Condition",
            max(ai_confidence, 0.1),
            "Analysis completed but requires professional review",
            confidence_flag="REQUIRES_PROFESSIONAL_REVIEW"
        )
        refined_conditions.append(fallback)
        refinement_reason = "Fallback diagnosis created"
    
    logging.info(f"Label refinement complete: {refinement_reason}")
    logging.info(f"Refined conditions: {[c.name for c in refined_conditions]}")
    
    return refined_conditions, refinement_reason

def enhance_foundational_label(
    foundational_name: str, 
    foundational_prob: float,
    ai_condition: str, 
    ai_reasoning: str
) -> SkinCondition:
    """Enhanced foundational diagnosis with AI insights."""
    
    # Create enhanced description
    enhanced_name = foundational_name
    enhanced_description = f"Foundational AI detected '{foundational_name}' with {foundational_prob:.1%} confidence."
    
    if ai_condition and ai_condition.lower() != foundational_name.lower():
        enhanced_description += f" Advanced AI analysis suggests potential refinement to '{ai_condition}'. "
    
    if ai_reasoning:
        enhanced_description += f" Clinical reasoning: {ai_reasoning}"
    
    return SkinCondition(
        id=f"enhanced_{foundational_name}",
        name=enhanced_name,
        probability=foundational_prob,
        description=enhanced_description,
        recommendations=["Enhanced diagnosis with AI insights", "Professional consultation recommended for confirmation"],
        severity=map_probability_to_severity(foundational_prob),
        affectedAreas=[],
        treatmentOptions=[],
        medicalTerms=["AI-Enhanced Diagnosis", "Foundational Model"]
    )

def create_ai_diagnosis(
    condition_name: str, 
    confidence: float, 
    reasoning: str,
    confidence_flag: str = ""
) -> SkinCondition:
    """Create AI-generated diagnosis with appropriate safety flags."""
    
    # Clean and format condition name
    formatted_name = condition_name.strip()
    if not formatted_name:
        formatted_name = "Unspecified Skin Condition"
    
    # Create description with confidence information
    description = f"AI-generated diagnosis based on comprehensive medical analysis. "
    description += f"Confidence level: {confidence:.1%}. "
    if reasoning:
        description += f"Clinical reasoning: {reasoning} "
    
    # Add safety warnings based on confidence
    recommendations = []
    medical_terms = ["AI-Generated Diagnosis"]
    
    if confidence >= 0.8:
        recommendations.extend([
            "High-confidence AI diagnosis",
            "Professional consultation recommended for treatment planning"
        ])
        medical_terms.append("High Confidence AI")
    elif confidence >= 0.6:
        recommendations.extend([
            "Moderate-confidence AI diagnosis",
            "Professional consultation strongly recommended",
            "Consider additional diagnostic tests"
        ])
        medical_terms.append("Moderate Confidence AI")
    else:
        recommendations.extend([
            "Preliminary AI assessment",
            "Professional dermatological evaluation required",
            "This assessment requires clinical confirmation"
        ])
        medical_terms.append("Preliminary Assessment")
    
    if confidence_flag:
        medical_terms.append(confidence_flag)
    
    return SkinCondition(
        id=f"ai_generated_{formatted_name.lower().replace(' ', '_')}",
        name=formatted_name,
        probability=confidence,
        description=description,
        recommendations=recommendations,
        severity=map_probability_to_severity(confidence),
        affectedAreas=[],
        treatmentOptions=[],
        medicalTerms=medical_terms
    )

def create_differential_diagnosis(condition_name: str, probability: float) -> SkinCondition:
    """Create a differential diagnosis entry."""
    return SkinCondition(
        id=f"differential_{condition_name.lower().replace(' ', '_')}",
        name=f"Differential: {condition_name}",
        probability=probability,
        description=f"Alternative diagnostic consideration with {probability:.1%} probability from foundational analysis.",
        recommendations=["Differential diagnosis for consideration", "Clinical evaluation needed for confirmation"],
        severity=map_probability_to_severity(probability),
        affectedAreas=[],
        treatmentOptions=[],
        medicalTerms=["Differential Diagnosis"]
    )

def format_foundational_conditions(conditions_dict: Dict[str, float]) -> List[SkinCondition]:
    """Format foundational model conditions into SkinCondition objects."""
    return [
        SkinCondition(
            id=name,
            name=name,
            probability=prob,
            description=f"Foundational model diagnosis with {prob:.1%} confidence.",
            recommendations=["Foundational AI diagnosis", "Consider advanced analysis"],
            severity=map_probability_to_severity(prob),
            affectedAreas=[],
            treatmentOptions=[],
            medicalTerms=["Foundational Model"]
        ) for name, prob in conditions_dict.items()
    ]

def is_similar_diagnosis(diagnosis1: str, diagnosis2: str) -> bool:
    """Check if two diagnoses are similar enough to be considered the same."""
    if not diagnosis1 or not diagnosis2:
        return False
    
    # Simple similarity check - can be enhanced with more sophisticated matching
    d1_clean = diagnosis1.lower().replace('-', ' ').replace('_', ' ')
    d2_clean = diagnosis2.lower().replace('-', ' ').replace('_', ' ')
    
    # Check for exact match or significant overlap
    if d1_clean == d2_clean:
        return True
    
    # Check if one is contained in the other (with some length requirement)
    if len(d1_clean) >= 4 and len(d2_clean) >= 4:
        if d1_clean in d2_clean or d2_clean in d1_clean:
            return True
    
    return False

# --- Main Analysis Function ---

async def perform_skin_analysis(
    request: SkinAnalysisRequest, 
    image_data_bytes: bytes
) -> EnhancedAnalysisResult:
    logging.info(f"🚀🚀🚀 PERFORM SKIN ANALYSIS STARTED - Session: {request.session_id}, User: {request.userId}")
    """
    Orchestrates the DermaDetectAI Core AI Pipeline as specified in the pipeline document:
    
    STAGE 1 - Pre-Processing:
    - Embeddings model converts image features into vector representations
    - Logistic regression generates initial differential diagnoses based on embeddings
    - Creates focused set of potential diagnoses to guide main AI
    
    STAGE 2 - Initial Visual Assessment:
    - MedGemma performs preliminary visual assessment based on image alone
    - Generates initial differential diagnoses requiring patient interaction for confirmation
    - NO definitive diagnosis - emphasizes limitations of image-only analysis
    """
    from medgemma_pipeline import run_medgemma_analysis
    from chatbot_pipeline import start_interactive_diagnosis
    start_time = time.time()
    
    # Check if this is a questions-first analysis with a session ID (static context is optional)
    has_session_id = bool(request.session_id)
    has_static_context = bool(request.static_context)
    if has_session_id:
        logging.info("Starting ENHANCED DermaDetectAI Pipeline Analysis with session ID")
        logging.info(f"Session ID: {request.session_id}")
        logging.info(f"Static context provided: {bool(request.static_context)}")
        if request.static_context:
            logging.info(f"Static context keys: {list(request.static_context.keys())}")
    else:
        logging.info("Starting DermaDetectAI Core AI Pipeline Analysis (traditional flow)")
    
    # --- STAGE 0: Image Pre-computation (FaceMesh, Foundation Embedding) ---
    logging.info("STAGE 0: Image preprocessing and feature extraction")
    image_np = preprocess_image_for_facemesh(image_data_bytes)
    mesh_points = extract_features_with_facemesh(image_np) if image_np is not None else None
    
    if not mesh_points and not request.isUploadedImage:
        logging.warning("Analysis aborted: No face detected in image.")
        return EnhancedAnalysisResult(
            conditions=[],
            originalImage=request.image,
            faceDetected=False,
            summary="No face detected in the image. Please ensure the image shows a clear view of the face.",
            analysisTime=time.time() - start_time,
        )

    # Generate foundation model embedding for the image
    logging.info("Generating foundation model embedding...")
    embedding = ml_get_foundation_model_embedding(image_data_bytes)
    if embedding is None:
        logging.error("CRITICAL: Foundation model embedding generation failed.")
        raise RuntimeError("Embedding generation failed - foundation model may not be loaded properly.")
        
    features_for_classifier = prepare_embedding_for_classifier(embedding)
    logging.info(f"Foundation embedding generated successfully (shape: {embedding.shape})")

    # --- STAGE 1: Pre-Processing - Initial Differential Diagnoses ---
    logging.info("STAGE 1: Pre-Processing - Generating initial differential diagnoses")
    
    # Use a lower threshold to get broader differential possibilities as per pipeline spec
    initial_conditions_dict = predict_combined_conditions_full(
        features_for_classifier, 
        threshold=0.08  # Lower threshold for broader differential diagnoses
    )
    
    # Always ensure we have some context for MedGemma, even if foundation model fails
    foundation_context = "Unknown"
    if not initial_conditions_dict:
        logging.warning("Foundation model returned no results. MedGemma will analyze without foundation hints.")
        initial_conditions_dict = {"Unknown_Condition": 0.05}  # Minimal placeholder
        foundation_context = "No foundation model results"
    else:
        foundation_context = ", ".join(initial_conditions_dict.keys())
    
    initial_diagnoses = list(initial_conditions_dict.keys())
    logging.info(f"Foundation model context: {foundation_context}")
    logging.info(f"Confidence scores: {[(name, f'{prob:.3f}') for name, prob in initial_conditions_dict.items()]}")

    # --- BYPASS EVALUATION ---
    should_use_medgemma_primary, max_foundational_confidence, bypass_reason = evaluate_foundational_confidence(initial_conditions_dict)
    logging.info(f"Bypass evaluation: {bypass_reason}")

    # Format initial diagnoses into SkinCondition objects with enhanced context
    initial_conditions_list = [
        SkinCondition(
            id=name,
            name=name,
            probability=prob,
            description=f"Foundation model hint. Confidence: {prob:.1%} - MedGemma will provide primary analysis",
            recommendations=["Awaiting comprehensive MedGemma analysis"],
            severity=map_probability_to_severity(prob),
            affectedAreas=[],
            treatmentOptions=[],
            medicalTerms=[]
        ) for name, prob in initial_conditions_dict.items()
    ]

    # --- STAGE 2: Initial Visual Assessment - MedGemma Analysis ---
    logging.info("STAGE 2: Initial Visual Assessment - MedGemma for preliminary analysis only")
    
    # Enhanced MedGemma availability check with detailed logging
    medgemma_available = False
    try:
        from medgemma_pipeline import is_medgemma_loaded, get_medgemma_pipe
        medgemma_available = is_medgemma_loaded()
        if not medgemma_available:
            logging.info("MedGemma not loaded for chatbot questions, attempting to load...")
            pipe = get_medgemma_pipe()
            medgemma_available = pipe is not None
        logging.info(f"MedGemma availability check: {medgemma_available}")
        # logging.info(f"  - medgemma_pipeline type: {type(pipe) if medgemma_available else 'None'}")
    except Exception as check_error:
        logging.warning(f"Error checking MedGemma availability: {check_error}")
        medgemma_available = False
    
    medgemma_diagnosis_data = None
    medgemma_treatment_data = None
    summary = "Foundation model provided context. MedGemma performed initial visual assessment - patient interaction required for diagnostic confirmation."

    # ALWAYS run MedGemma if available - no dependency on foundation model results
    if medgemma_available:
        logging.info("MedGemma pipeline is available - proceeding with initial visual assessment (foundation model bypass)")
        try:
            image_pil = Image.open(io.BytesIO(image_data_bytes))
            
            # Enhanced context for MedGemma - reflects foundation model reliability
            # Determine hint strength based on new stringent thresholds
            if max_foundational_confidence >= 0.90:
                hint_strength = "strong"
                analysis_mode = "foundation_assisted_strong"
            elif max_foundational_confidence >= 0.75:
                hint_strength = "moderate" 
                analysis_mode = "foundation_assisted_moderate"
            elif max_foundational_confidence >= 0.50:
                hint_strength = "weak"
                analysis_mode = "foundation_assisted_weak"
            else:
                hint_strength = "none"
                analysis_mode = "pure_medgemma"
            
            differential_context = {
                "differential_diagnoses": foundation_context,
                "confidence_scores": {name: f"{prob:.1%}" for name, prob in initial_conditions_dict.items()},
                "foundation_reliability": hint_strength,
                "foundation_model_bypass": max_foundational_confidence < 0.50,  # Updated threshold
                "analysis_mode": analysis_mode,
                "max_foundation_confidence": f"{max_foundational_confidence:.1%}"
            }
            
            # MEDICAL GRADE: Add comprehensive static context if available (questions-first flow)
            if has_static_context and request.static_context:
                static_ctx = request.static_context
                
                patient_context = {}
                
                # Handle new sessionStorage format where static_context contains the answers directly
                if static_ctx and 'answers' in static_ctx:
                    logging.info("Processing static answers from sessionStorage format")
                    for answer in static_ctx['answers']:
                        if answer['question_id'] == "age_range":
                            patient_context["patient_age"] = ", ".join(answer['answer'])
                        elif answer['question_id'] == "symptom_duration":
                            patient_context["symptom_duration"] = ", ".join(answer['answer'])
                        elif answer['question_id'] == "symptom_evolution":
                            patient_context["symptom_evolution"] = ", ".join(answer['answer'])
                        elif answer['question_id'] == "drug_allergies":
                            patient_context["drug_allergies"] = ", ".join(answer['answer'])
                        elif answer['question_id'] == "pregnancy_status":
                            patient_context["pregnancy_status"] = ", ".join(answer['answer'])
                        elif answer['question_id'] == "skin_sensitivities":
                            patient_context["skin_sensitivities"] = ", ".join(answer['answer'])
                        elif answer['question_id'] == "previous_treatments":
                            patient_context["previous_treatments"] = ", ".join(answer['answer'])
                        elif answer['question_id'] == "current_medications":
                            patient_context["current_medications"] = ", ".join(answer['answer'])
                else:
                    # Fallback: Try to get from session bridge (legacy format)
                    from session_bridge import get_unified_session
                    unified_session = get_unified_session(request.session_id)
                    
                    if unified_session and unified_session.pre_analysis_session and unified_session.pre_analysis_session.static_answers:
                        logging.info("Processing static answers from session bridge format")
                        for answer in unified_session.pre_analysis_session.static_answers:
                            if answer.question_id == "age_range":
                                patient_context["patient_age"] = ", ".join(answer.answer)
                            elif answer.question_id == "symptom_duration":
                                patient_context["symptom_duration"] = ", ".join(answer.answer)
                            elif answer.question_id == "symptom_evolution":
                                patient_context["symptom_evolution"] = ", ".join(answer.answer)
                            elif answer.question_id == "drug_allergies":
                                patient_context["drug_allergies"] = ", ".join(answer.answer)
                            elif answer.question_id == "pregnancy_status":
                                patient_context["pregnancy_status"] = ", ".join(answer.answer)
                            elif answer.question_id == "skin_sensitivities":
                                patient_context["skin_sensitivities"] = ", ".join(answer.answer)
                            elif answer.question_id == "previous_treatments":
                                patient_context["previous_treatments"] = ", ".join(answer.answer)
                            elif answer.question_id == "current_medications":
                                patient_context["current_medications"] = ", ".join(answer.answer)
                            elif answer.question_id == "gender":
                                patient_context["patient_gender"] = ", ".join(answer.answer)
                            elif answer.question_id == "primary_location":
                                patient_context["primary_concern_location"] = ", ".join(answer.answer)
                            elif answer.question_id == "affected_areas":
                                patient_context["affected_areas"] = ", ".join(answer.answer)
                            elif answer.question_id == "lesion_appearance":
                                patient_context["lesion_appearance"] = ", ".join(answer.answer)
                            elif answer.question_id == "associated_symptoms":
                                patient_context["associated_symptoms"] = ", ".join(answer.answer)
                            elif answer.question_id == "family_history":
                                patient_context["family_history"] = ", ".join(answer.answer)
                            elif answer.question_id == "previous_dermatologist":
                                patient_context["previous_dermatologist"] = ", ".join(answer.answer)
                            elif answer.question_id == "sun_exposure":
                                patient_context["sun_exposure"] = ", ".join(answer.answer)
                            elif answer.question_id == "known_triggers":
                                patient_context["known_triggers"] = ", ".join(answer.answer)
                
                # Add patient context directly to differential_context for MedGemma prompt
                differential_context.update(patient_context)
                
                differential_context["static_patient_context"] = {
                    "session_id": request.session_id,
                    "patient_medical_history": patient_context,
                    "context_note": "Patient medical history collected before image analysis",
                    "medical_context_available": len(patient_context) > 0
                }
                # ✅ FIX: Add session_id at top level for unified pipeline logging
                differential_context["session_id"] = request.session_id
                logging.info(f"✅ MEDICAL CONTEXT: Enhanced MedGemma with patient history from session {request.session_id}")
                logging.info(f"📋 Patient context keys: {list(patient_context.keys())}")
            
            # Add top candidate only if we have strong or moderate confidence
            if initial_conditions_dict and max_foundational_confidence >= 0.75:
                differential_context["top_candidate"] = max(initial_conditions_dict.items(), key=lambda x: x[1])[0]
                differential_context["top_candidate_note"] = "High confidence foundation model suggestion"
            elif initial_conditions_dict and max_foundational_confidence >= 0.50:
                differential_context["top_candidate"] = max(initial_conditions_dict.items(), key=lambda x: x[1])[0]
                differential_context["top_candidate_note"] = "Low confidence foundation model suggestion - verify independently"
            else:
                differential_context["top_candidate"] = "Direct image analysis required"
                differential_context["top_candidate_note"] = "Foundation model unreliable - perform independent analysis"
            
            logging.info(f"Running MedGemma primary analysis with context: {differential_context['differential_diagnoses']}")
            logging.info(f"Analysis mode: {differential_context['analysis_mode']}")
            
            # STAGE 2A: MedGemma Chained Analysis
            medgemma_start_time = time.time()
            final_assessment = {}
            try:
                # 1. Get Image Quality
                quality_context = {"session_id": request.session_id} if request.session_id else {}
                quality_data = await run_medgemma_analysis(image_pil, 'image_quality_only', quality_context)
                final_assessment['image_quality_check'] = quality_data

                # 2. Get Observable Features
                features_data = await run_medgemma_analysis(image_pil, 'observable_features_only', differential_context)
                final_assessment['observable_features'] = features_data

                # 3. Get Preliminary Assessment
                assessment_data = await run_medgemma_analysis(image_pil, 'preliminary_assessment_only', differential_context)
                final_assessment['preliminary_assessment'] = assessment_data
                
                # Create context for subsequent calls
                chained_context = {
                    "preliminary_assessment": json.dumps(assessment_data),
                    "patient_context": json.dumps(differential_context),
                    "session_id": request.session_id  # ✅ FIX: Add session_id to chained context
                }

                # 4. Get Differential Possibilities
                diff_data = await run_medgemma_analysis(image_pil, 'differential_possibilities_only', chained_context)
                final_assessment['differential_possibilities'] = diff_data

                # 5. Get Required Patient Input
                input_data = await run_medgemma_analysis(image_pil, 'required_patient_input_only', chained_context)
                final_assessment['required_patient_input'] = input_data

                # 6. Get Clinical Correlation
                correlation_data = await run_medgemma_analysis(image_pil, 'clinical_correlation_only', chained_context)
                final_assessment['clinical_correlation_needed'] = correlation_data
                
                medgemma_diagnosis_data = final_assessment
                logging.info(f"MedGemma chained analysis completed in {time.time() - medgemma_start_time:.2f}s")
                
            except Exception as medgemma_error:
                logging.error(f"MedGemma chained analysis failed: {type(medgemma_error).__name__}: {repr(str(medgemma_error))}")
                medgemma_diagnosis_data = {"error": f"Medgemma chained analysis failed: {str(medgemma_error)}"}

            # Process MedGemma results and map to frontend-expected structure
            if medgemma_diagnosis_data and 'error' not in medgemma_diagnosis_data:
                # Extract actual data structures from chained analysis
                preliminary_assessment = medgemma_diagnosis_data.get('preliminary_assessment', {})
                observable_features = medgemma_diagnosis_data.get('observable_features', {})
                differential_possibilities = medgemma_diagnosis_data.get('differential_possibilities', [])
                clinical_correlation = medgemma_diagnosis_data.get('clinical_correlation_needed', {})
                
                # Get primary diagnosis info
                primary_diagnosis = preliminary_assessment.get('most_likely_condition', 'Unknown Condition')
                confidence = preliminary_assessment.get('confidence', 0.0)
                
                # Map to MedGemmaDiagnosis schema structure that frontend expects
                mapped_diagnosis_data = {
                    # Map preliminary_assessment to primary_diagnosis (PrimaryDiagnosisDetail)
                    'primary_diagnosis': {
                        'condition': preliminary_assessment.get('most_likely_condition', 'Unknown Condition'),
                        'confidence': float(preliminary_assessment.get('confidence', 0.0)),
                        'assessment_summary': preliminary_assessment.get('assessment_summary', 'Preliminary dermatological assessment completed'),
                        'detailed_reasoning': preliminary_assessment.get('detailed_reasoning', 'Analysis based on visual findings and clinical context')
                    },
                    
                    # Extract visual features from observable_features with full detail
                    'visual_key_features': [
                        f"Primary Lesions: {observable_features.get('primary_lesions', 'Primary lesions identified')}",
                        f"Distribution Pattern: {observable_features.get('distribution_pattern', 'Distribution pattern analyzed')}",
                        f"Secondary Features: {observable_features.get('secondary_features', 'Secondary features noted')}",
                        f"Skin Type Indicators: {observable_features.get('skin_type_indicators', 'Skin type indicators assessed')}",
                        f"Phototype Estimation: {observable_features.get('phototype_estimation', 'Phototype estimation completed')}"
                    ],
                    
                    # Map severity from observable_features (SeverityAssessmentDetail)
                    'severity_assessment': {
                        'level': _extract_severity_level(observable_features.get('severity_assessment', 'moderate')),
                        'criteria': observable_features.get('severity_assessment', 'Severity assessed based on clinical presentation and visual features')
                    },
                    
                    # Create critical review structure (CriticalReviewDetail)
                    'critical_review_of_initial_ai': {
                        'evaluation': 'Comprehensive multi-stage AI analysis completed',
                        'justification': 'Chained analysis approach provides thorough assessment integrating multiple analytical perspectives',
                        'refined_differential_diagnoses': differential_possibilities if isinstance(differential_possibilities, list) else []
                    },
                    
                    # Create comprehensive clinical notes with full detail
                    'final_clinical_notes': f"Clinical Assessment: {primary_diagnosis} (Confidence: {confidence:.0%}). " + 
                                          f"Primary Lesions: {observable_features.get('primary_lesions', 'Lesions identified')}. " +
                                          f"Distribution: {observable_features.get('distribution_pattern', 'Pattern analyzed')}. " +
                                          f"Secondary Features: {observable_features.get('secondary_features', 'Features noted')}. " +
                                          f"Severity: {observable_features.get('severity_assessment', 'Assessment pending')}. " +
                                          f"Skin Type: {observable_features.get('skin_type_indicators', 'Indicators assessed')}. " +
                                          f"Phototype: {observable_features.get('phototype_estimation', 'Estimation completed')}. " +
                                          f"Clinical Correlation: {clinical_correlation.get('diagnostic_certainty', 'Further correlation recommended')}."
                }
                
                # Use the mapped data instead of the raw chained data
                medgemma_diagnosis_data = mapped_diagnosis_data
                
                severity = mapped_diagnosis_data['severity_assessment']['level']
                
                logging.info(f"MedGemma Initial Assessment Complete - {primary_diagnosis} (Confidence: {confidence:.1%}, Severity: {severity})")
                logging.info(f"Mapped data structure: {list(mapped_diagnosis_data.keys())}")
                
                # Treatment analysis will be generated AFTER final diagnosis through chatbot interaction
                logging.info("Treatment analysis deferred until after final diagnosis is determined through user interaction")
                
                total_medgemma_time = time.time() - medgemma_start_time
                summary = f"MedGemma Initial Assessment Complete in {total_medgemma_time:.2f}s. Preliminary Assessment: {primary_diagnosis} (Confidence: {confidence:.1%}). Patient interaction required for diagnostic confirmation."
            else:
                error_msg = medgemma_diagnosis_data.get('error', 'Unknown error') if medgemma_diagnosis_data else 'No response'
                logging.error(f"MedGemma primary analysis failed: {error_msg}")
                summary = "Foundation model provided context, but MedGemma initial assessment encountered issues."

        except Exception as e:
            logging.error(f"Critical error during MedGemma primary analysis: {e}")
            summary = "Foundation model provided context. MedGemma initial assessment encountered technical difficulties."
    else:
        logging.warning("MedGemma pipeline not available - falling back to foundation model only")
        summary = "MedGemma unavailable. Using foundation model results only."

    # --- STAGE 3: Generate Chatbot Questions (Only if MedGemma succeeded) ---
    logging.info("STAGE 3: Generating chatbot questions for user interaction")
    
    chatbot_questions = None
    # This block is now just a placeholder. The actual session creation is moved to initialize_chatbot_session
    # and called from api_routes.py AFTER analysis_id is available.
    medgemma_diagnosis_success = medgemma_diagnosis_data and 'error' not in medgemma_diagnosis_data
    
    if medgemma_diagnosis_success:
        chatbot_questions = {"available": True} # Signal to api_routes that session creation should proceed
    else:
        chatbot_questions = {"available": False, "error": "MedGemma diagnosis failed, cannot start chat."}
    
    # --- STAGE 4: Label Refinement & Final Result Compilation ---
    logging.info("STAGE 4: Applying label refinement and compiling comprehensive analysis results")
    
    # Apply label refinement if needed
    final_conditions_list = initial_conditions_list
    refinement_applied = False
    
    if should_use_medgemma_primary and medgemma_diagnosis_data and 'error' not in medgemma_diagnosis_data:
        try:
            logging.info("Applying AI label refinement...")
            refined_conditions, refinement_reason = await refine_diagnostic_labels(
                medgemma_diagnosis_data,
                initial_conditions_dict,
                max_foundational_confidence
            )
            final_conditions_list = refined_conditions
            refinement_applied = True
            logging.info(f"Label refinement applied: {refinement_reason}")
            
            # Update summary to reflect refinement
            if "Primary diagnosis:" in summary:
                summary += f" (Label refinement: {refinement_reason})"
            else:
                summary += f" Label refinement applied: {refinement_reason}"
                
        except Exception as refinement_error:
            logging.error(f"Label refinement failed: {refinement_error}")
            logging.info("Falling back to original foundational conditions")
            # Keep original conditions on refinement failure
    
    if not refinement_applied:
        logging.info(f"Label refinement not applied. Reason: {bypass_reason}")
    
    skin_tone_results = analyze_skin_tone_from_bytes(image_data_bytes)
    analysis_time = time.time() - start_time

    # Final check before creating pydantic model for the response
    is_medgemma_diag_valid = medgemma_diagnosis_data and 'error' not in medgemma_diagnosis_data

    # Create and validate MedGemmaDiagnosis object for EnhancedAnalysisResult
    medgemma_diagnosis_for_result = None
    if is_medgemma_diag_valid and medgemma_diagnosis_data:
        try:
            # Create proper MedGemmaDiagnosis object
            medgemma_diagnosis_for_result = MedGemmaDiagnosis(**medgemma_diagnosis_data)
            logging.info("✅ MedGemma diagnosis object created and validated")
        except Exception as validation_error:
            logging.error(f"❌ MedGemma diagnosis validation failed: {validation_error}")
            logging.error(f"❌ Diagnosis data keys: {list(medgemma_diagnosis_data.keys()) if medgemma_diagnosis_data else 'None'}")
            medgemma_diagnosis_for_result = None

    final_result = EnhancedAnalysisResult(
        conditions=final_conditions_list,
        medgemma_diagnosis=medgemma_diagnosis_for_result,  # Pass as MedGemmaDiagnosis object
        medgemma_treatment=None,  # Treatment will be generated after final diagnosis through chatbot
        originalImage=request.image,
        faceDetected=bool(mesh_points),
        faceMeshPoints=mesh_points,
        skinTone=skin_tone_results.get('dominant_hex', '#FFFFFF'),
        skintoneDetail=skin_tone_results,
        summary=summary,
        analysisTime=analysis_time,
        recommendedProducts=[],  # Will be enhanced based on treatment recommendations after final diagnosis
        chatbot_questions=chatbot_questions  # Chatbot questions integrated in pipeline
    )
    
    logging.info(f"DermaDetectAI Core AI Pipeline Analysis Complete in {analysis_time:.2f}s")
    logging.info(f"✅✅✅ PERFORM SKIN ANALYSIS COMPLETED - Session: {request.session_id}")
    return final_result


async def initialize_chatbot_session(
    session_id: str,
    analysis_id: int,
    image: Image.Image,
    initial_diagnosis: Dict[str, Any],
    static_context: Optional[Dict[str, Any]],
    user_id: Optional[str],
    analysis_result_obj: 'EnhancedAnalysisResult'  # ✅ ADDED: Pass the result object to modify it
) -> Optional[str]:
    """
    Initializes or migrates a chatbot session AFTER the analysis_id has been created.
    This is the single, reliable entry point for creating a session linked to an analysis.
    """
    try:
        from chatbot_pipeline import generate_followup_questions, generate_direct_treatment_for_simple_case
        from session_bridge import SessionBridge, ensure_session_continuity
        from pre_analysis_logic import PreAnalysisManager
        from pre_analysis_schemas import StaticAnswer

        has_static_context = bool(static_context)
        
        logging.info(f"🚀 INITIALIZING CHATBOT - Analysis ID: {analysis_id}, Session ID: {session_id}")

        # ✅ CRITICAL FIX: Smart flow control based on diagnosis
        diagnosis_condition = initial_diagnosis.get("primary_diagnosis", {}).get("condition", "")
        diagnosis_confidence_raw = initial_diagnosis.get("primary_diagnosis", {}).get("confidence", "")
        
        # Handle both string and float confidence values
        if isinstance(diagnosis_condition, str):
            diagnosis_condition = diagnosis_condition.lower()
        else:
            diagnosis_condition = str(diagnosis_condition).lower()
            
        if isinstance(diagnosis_confidence_raw, str):
            diagnosis_confidence = diagnosis_confidence_raw.lower()
        else:
            diagnosis_confidence = str(diagnosis_confidence_raw).lower()
        
        # Define conditions that don't need extensive questioning - ONLY HEALTHY SKIN
        healthy_conditions = [
            "normal skin", "healthy skin", "no pathology", "normal appearance",
            "minor skin variation", "cosmetic concern only", "no significant findings",
            "healthy appearance", "no visible pathology"
        ]
        
        # ✅ DECISION LOGIC: Skip questions ONLY for truly healthy/normal skin
        should_skip_questions = any(healthy_term in diagnosis_condition for healthy_term in healthy_conditions)
        
        if should_skip_questions:
            logging.info(f"🎯 SMART FLOW: Skipping extensive questions for '{diagnosis_condition}' (confidence: {diagnosis_confidence})")
            
            # Generate direct treatment without questions
            try:
                treatment_result = await generate_direct_treatment_for_simple_case(
                    diagnosis_condition, initial_diagnosis, static_context
                )
                
                analysis_result_obj.chatbot_questions = {
                    "available": False,
                    "session_id": session_id,
                    "questions": [],
                    "reasoning": f"Direct treatment provided for {diagnosis_condition}. No additional questions needed for this straightforward case.",
                    "initial_diagnosis": initial_diagnosis,
                    "flow_type": "direct_treatment"
                }
                
                # Add direct treatment to the analysis result
                if treatment_result:
                    analysis_result_obj.direct_treatment = treatment_result
                    logging.info(f"✅ SMART FLOW: Generated direct treatment for simple case: {diagnosis_condition}")
                
                return session_id
                
            except Exception as treatment_error:
                logging.error(f"❌ Failed to generate direct treatment for simple case: {treatment_error}")
                # Fall back to question flow if direct treatment fails
                logging.info("🔄 Falling back to question flow due to treatment generation error")
        else:
            logging.info(f"🔄 COMPLEX CASE: Starting question flow for '{diagnosis_condition}' (confidence: {diagnosis_confidence})")

        if has_static_context and session_id:
            # Ensure pre-analysis session exists from the static context provided
            existing_session = PreAnalysisManager.get_diagnostic_session(session_id)
            if not existing_session and static_context and 'answers' in static_context:
                logging.info(f"📝 Creating PRE-ANALYSIS SESSION: {session_id} on-the-fly")
                static_answers = [StaticAnswer(**ans) for ans in static_context['answers']]
                PreAnalysisManager.create_diagnostic_session(
                    answers=static_answers, user_id=user_id, session_id=session_id
                )
            
            # Migrate the session, now with the correct analysis_id
            chatbot_session_id = SessionBridge.migrate_pre_analysis_to_chatbot(
                session_id, image, initial_diagnosis, analysis_id=analysis_id
            )
            if not chatbot_session_id:
                raise RuntimeError(f"Failed to migrate pre-analysis session {session_id}")
            # ✅ CRITICAL: Ensure session ID consistency - migration should preserve original ID
            if chatbot_session_id != session_id:
                logging.warning(f"⚠️ SESSION ID CHANGED during migration: {session_id} → {chatbot_session_id}")
                # Use the returned session_id from migration
        else:
            # Traditional flow: create a new session from scratch
            from chatbot_session_manager import create_chatbot_session
            chatbot_session_id = session_id or generate_temp_session_id()
            create_chatbot_session(chatbot_session_id, image, initial_diagnosis, analysis_id=analysis_id)

        # Now that the session is guaranteed to exist with the correct analysis_id, generate questions
        from chatbot_session_manager import get_chatbot_session
        session = get_chatbot_session(chatbot_session_id)
        if not session:
             raise RuntimeError(f"Could not retrieve newly created session {chatbot_session_id}")

        questions_result = await generate_followup_questions(session)
        
        if questions_result and "questions" in questions_result and "error" not in questions_result:
            # ✅ CRITICAL FIX: Directly update the analysis_result object with the questions
            analysis_result_obj.chatbot_questions = {
                "available": True,
                "session_id": chatbot_session_id,
                "questions": questions_result["questions"],
                "reasoning": questions_result.get("reasoning", ""),
                "initial_diagnosis": initial_diagnosis
            }
            logging.info(f"✅ Generated and ATTACHED {len(questions_result['questions'])} questions to the analysis result")
            return chatbot_session_id
        else:
            error_msg = questions_result.get("error", "Failed to generate questions") if questions_result else "No response"
            logging.error(f"❌ Question generation failed for session {chatbot_session_id}: {error_msg}")
            return None

    except Exception as e:
        logging.error(f"❌ Critical error during chatbot session initialization: {e}")
        return None


# --- Helper Functions ---
def map_probability_to_severity(probability: float) -> str:
    """Maps a prediction probability to a categorical severity level."""
    if probability < 0.3:
        return "low"
    elif probability < 0.7:
        return "medium"
    else:
        return "high"

def _extract_severity_level(severity_text: str) -> str:
    """Extract severity level from MedGemma severity assessment text."""
    if not severity_text:
        return "Moderate"
    
    # Convert to lowercase for matching
    severity_lower = severity_text.lower()
    
    # Extract the first word that indicates severity
    if 'mild' in severity_lower or 'light' in severity_lower:
        return "Mild"
    elif 'severe' in severity_lower or 'intense' in severity_lower or 'heavy' in severity_lower:
        return "Severe"
    elif 'moderate' in severity_lower or 'medium' in severity_lower:
        return "Moderate"
    else:
        # Extract first word and capitalize
        first_word = severity_text.split()[0] if severity_text.split() else "Moderate"
        return first_word.capitalize() 