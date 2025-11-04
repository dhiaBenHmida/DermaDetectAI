import asyncio
import logging
from typing import Dict, List, Any, Optional, Tuple
import uuid
from PIL import Image
from datetime import datetime
import json
import re
# from medgemma_pipeline import run_medgemma_analysis # <-- MOVE
# from enhanced_question_flow import get_enhanced_question_batch_v2 # <-- MOVE
from session_utils import generate_chatbot_session_id
from cache_service import cache_service # <-- IMPORT NEW SERVICE
from session_bridge import get_unified_session
from static_questions import StaticQuestionsManager
from chatbot_session_manager import ChatbotSession, create_chatbot_session, get_chatbot_session

# REMOVED: Global conversation state storage is now handled by the persistent Redis CacheService.
# conversation_sessions: Dict[str, Dict[str, Any]] = {}

# NOTE: Static prompts removed - this system now uses completely adaptive questions
# from adaptive_questions.py that are generated dynamically by AI based on the 
# specific diagnosed condition. No hardcoded examples or static values.

async def generate_followup_questions(
    session: ChatbotSession
) -> Dict[str, Any]:
    """Generate batch of 3 questions using enhanced flow system."""
    from medgemma_pipeline import run_medgemma_analysis
    from enhanced_question_flow import get_enhanced_question_batch_v2
    
    logging.info("🚀🚀🚀 CHATBOT PIPELINE - generate_followup_questions CALLED! 🚀🚀🚀")
    logging.info(f"📋 CHATBOT INPUT: session_id={session.session_id}")
    logging.info(f"📋 CHATBOT INPUT: conversation_history length={len(session.conversation_history)}")
    
    try:
        # Extract primary diagnosis from initial diagnosis with defensive programming
        initial_diag_details = session.initial_diagnosis or {}
        
        # --- NEW ROBUST EXTRACTION LOGIC ---
        primary_diag_info = {}
        if 'preliminary_assessment' in initial_diag_details:
            # Handle the chained analysis structure
            prelim_assess = initial_diag_details['preliminary_assessment']
            primary_diag_info = {
                'condition': prelim_assess.get('most_likely_condition'),
                'confidence': prelim_assess.get('confidence', '0.0')
            }
        elif 'primary_diagnosis' in initial_diag_details:
            # Handle the direct diagnosis structure
            primary_diag_info = initial_diag_details.get('primary_diagnosis', {})
        # --- END NEW LOGIC ---

        primary_diagnosis = primary_diag_info.get('condition', 'Unknown Condition')
        raw_confidence = primary_diag_info.get('confidence', 'Visual-only')
        
        # NO FALLBACK - Missing diagnosis is a critical error
        if not primary_diagnosis or primary_diagnosis == 'Unknown Condition':
            logging.error(f"❌ NO PRIMARY DIAGNOSIS: Session {session.session_id} missing diagnosis - cannot generate questions")
            raise ValueError(f"Session {session.session_id} has no primary diagnosis. Cannot generate questions without diagnosis.")
        
        # Convert text confidence to numeric value
        confidence_mapping = {
            'High': 0.9,
            'Medium': 0.7,
            'Low': 0.4,
            'Visual-only': 0.6,
            'Requires-patient-input': 0.5,
            'Cannot-assess-visually': 0.3,
            'Cannot Assess': 0.2
        }
        
        # Handle compound confidence strings like "Visual-only | Requires-patient-input"
        confidence = 0.5  # default
        if isinstance(raw_confidence, str):
            # Split by | and get the first part for mapping
            first_part = raw_confidence.split('|')[0].strip() if '|' in raw_confidence else raw_confidence.strip()
            confidence = confidence_mapping.get(first_part, 0.5)
        elif isinstance(raw_confidence, (int, float)):
            confidence = float(raw_confidence)
        
        logging.info(f"🚀 Enhanced Questions - Raw confidence: '{raw_confidence}' -> Numeric: {confidence}")
        
        # Get already answered questions from session history
        answered_questions = {}

        # Create a single map of static question texts for efficient lookup
        static_q_map = {q.question_id: q.question_text for q in StaticQuestionsManager.get_essential_static_questions()}

        # Add pre-analysis static questions with their full text
        try:
            unified_session = get_unified_session(session.session_id)
            if unified_session and unified_session.pre_analysis_session and unified_session.pre_analysis_session.static_answers:
                for static_answer in unified_session.pre_analysis_session.static_answers:
                    answer_text = ", ".join(static_answer.answer) if isinstance(static_answer.answer, list) else str(static_answer.answer)
                    question_text = static_q_map.get(static_answer.question_id, static_answer.question_id)
                    answered_questions[static_answer.question_id] = {"answer": answer_text, "text": question_text}
                logging.info(f"✅ CONTEXT BUILD - Added {len(unified_session.pre_analysis_session.static_answers)} static Q&As to context")
        except Exception as static_error:
            logging.warning(f"Could not retrieve pre-analysis questions for context: {static_error}")

        # Then, add interactive follow-up questions from conversation history
        for entry in session.conversation_history:
            if entry["type"] == "user_response":
                question_id = entry.get("question_id")
                answer = entry.get("answer")
                question_text = entry.get("question") # This text is saved by the robust add_user_response method
                if question_id and answer and question_text:
                    answered_questions[question_id] = {"answer": answer, "text": question_text}

        logging.info(f"🚀 CHATBOT PIPELINE: Enhanced Questions - Generating for {primary_diagnosis} (confidence: {confidence})")
        logging.info(f"📋 CHATBOT PIPELINE: Already answered: {list(answered_questions.keys())}")
        
        # 🔍 ENHANCED DEBUG: Log detailed answered questions for troubleshooting
        logging.info(f"🔍 DEBUG: Total answered questions count: {len(answered_questions)}")
        for q_id, data in answered_questions.items():
            if isinstance(data, dict):
                answer = data.get("answer", "")
                text = data.get("text", "")
                logging.info(f"🔍 DEBUG: Q_ID={q_id}, Answer='{answer[:50]}...', Text='{text[:50]}...'")
            else:
                logging.info(f"🔍 DEBUG: Q_ID={q_id}, Invalid data format: {type(data)}")
        
        # 🔍 DEBUG: Log conversation history details
        logging.info(f"🔍 DEBUG: Conversation history length: {len(session.conversation_history)}")
        user_response_count = sum(1 for entry in session.conversation_history if entry.get("type") == "user_response")
        logging.info(f"🔍 DEBUG: User response entries in history: {user_response_count}")
        
        logging.info(f"🔍 CHATBOT PIPELINE: About to call get_enhanced_question_batch_v2...")
        
        try:
            # Generate enhanced question batch with AI-focused flow
            logging.info(f"🎯 CHATBOT PIPELINE: Calling enhanced_question_flow.get_enhanced_question_batch_v2")
            question_batch = await get_enhanced_question_batch_v2(
                diagnosis=primary_diagnosis,
                confidence=confidence,
                answered_questions=answered_questions,
                session_id=session.session_id
            )
            logging.info(f"✅ CHATBOT PIPELINE: Enhanced question flow returned successfully")
            
            # The logic to check for a final batch and raise an exception has been moved
            # to the main conversation handler (continue_conversation_progressive) to prevent
            # crashes during the initial question generation. This function's sole responsibility
            # is now to generate a batch of questions.
            
            # Validate all questions have required structure
            logging.info(f"🔍 CHATBOT PIPELINE: VALIDATION: Received {len(question_batch.questions)} questions from AI")
            valid_questions = []
            for i, q in enumerate(question_batch.questions):
                logging.info(f"🔍 VALIDATION: Question {i+1}: {q.get('question_id', 'NO_ID')} - Keys: {list(q.keys())}")
                if all(key in q for key in ["question_id", "question_text", "options", "rationale"]):
                    valid_questions.append(q)
                    logging.info(f"✅ VALIDATION: Question {i+1} passed validation")
                else:
                    missing_keys = [key for key in ["question_id", "question_text", "options", "rationale"] if key not in q]
                    logging.warning(f"⚠️ Invalid question structure: {q.get('question_id', 'unknown')} - Missing: {missing_keys}")
            
            logging.info(f"🔍 VALIDATION: {len(valid_questions)} out of {len(question_batch.questions)} questions passed validation")
            
            # ✅ NEW: Store questions permanently in session history before setting current_questions
            if valid_questions:
                session.store_questions(valid_questions)
                logging.info(f"✅ STORED: {len(valid_questions)} questions in permanent session history")
            
            if not valid_questions:
                logging.error("❌ No valid questions were generated by the AI model. This can happen due to content safety filters or an issue with the model's response format.")
                # Return an error state to the user instead of proceeding with an empty batch
                return {
                    "error": "Could not generate the next set of questions. The AI model may have filtered the response for safety reasons. Please try rephrasing your previous answers or proceed to manual consultation.",
                    "questions": [],
                    "reasoning": "Failed to generate a valid batch of follow-up questions.",
                    "available": False
                }
                
        except Exception as e:
            # Re-raise exceptions to be handled by the caller, which has the full context.
            # The old logic to check for "ready for refinement" is no longer needed here.
            logging.error(f"❌ Question generation failed due to an error in the enhanced flow: {e}", exc_info=True)
            return {
                "error": "Question generation temporarily unavailable",
                "questions": [],
                "reasoning": "AI question generation is currently unavailable. Please proceed with manual consultation.",
                "available": False
            }
        
        # Format questions for frontend
        formatted_questions = []
        for q in valid_questions:
            formatted_q = {
                "question_id": q["question_id"],
                "question_text": q["question_text"],
                "options": q["options"],
                "rationale": q["rationale"],
                "allow_multiple_selection": q.get("allow_multiple_selection", False),
                "allow_other_option": q.get("allow_other_option", False),
                "other_placeholder": q.get("other_placeholder", "Please specify..."),
                "is_crucial": q.get("is_crucial", False),
                "is_validation": q.get("is_validation", False)
            }
            formatted_questions.append(formatted_q)
        
        # Store current questions in session
        session.current_questions = formatted_questions
        session.conversation_history.append({
            "type": "generated_batch_questions",
            "content": {
                "questions": formatted_questions,
                "batch_type": question_batch.batch_type,
                "reasoning": question_batch.reasoning
            },
            "timestamp": datetime.now().isoformat()
        })
        
        logging.info(f"✅ CHATBOT PIPELINE: Generated {question_batch.batch_type} batch with {len(formatted_questions)} questions")
        
        result = {
            "success": True,
            "questions": formatted_questions,
            "reasoning": question_batch.reasoning,
            "batch_info": {
                "type": question_batch.batch_type,
                "total_questions": len(formatted_questions),
                "is_final": question_batch.is_final_batch,
                "progress": f"Batch {len(answered_questions) // 3 + 1}"
            }
        }
        
        logging.info(f"🎯 CHATBOT PIPELINE: Returning {len(formatted_questions)} formatted questions")
        return result
        
    except Exception as e:
        logging.error(f"❌ CHATBOT PIPELINE: Enhanced question generation failed: {e}", exc_info=True)
        # Re-raise the exception to be handled by the main conversation loop
        raise

# Fallback function removed - using AI-generated questions only

async def generate_direct_treatment_for_simple_case(
    diagnosis: str, 
    initial_diagnosis: Dict[str, Any], 
    static_context: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """
    Generate direct treatment for simple/healthy cases without extensive questioning
    """
    logging.info(f"🎯 DIRECT TREATMENT: Generating for {diagnosis}")
    
    # Extract basic patient info from static context
    age_info = "adult"
    allergies = "none reported"
    pregnancy_status = "not specified"
    
    if static_context and 'answers' in static_context:
        for answer in static_context['answers']:
            if answer['question_id'] == 'age_range':
                age_info = answer['answer'][0] if answer['answer'] else 'adult'
            elif answer['question_id'] == 'drug_allergies':
                allergies = ', '.join(answer['answer']) if answer['answer'] else 'none reported'
            elif answer['question_id'] == 'pregnancy_status':
                pregnancy_status = answer['answer'][0] if answer['answer'] else 'not specified'
    
    # Generate treatment ONLY for truly healthy/normal skin
    diagnosis_lower = diagnosis.lower()
    
    if any(term in diagnosis_lower for term in ["normal skin", "healthy skin", "no pathology", "normal appearance", "no visible pathology", "healthy appearance"]):
        return {
            "treatment_type": "preventive_care",
            "primary_recommendation": "Maintain current healthy skin with basic skincare routine",
            "topical_therapy": {
                "morning": "Gentle cleanser + broad-spectrum SPF 30+ sunscreen",
                "evening": "Gentle cleanser + moisturizer suitable for your skin type"
            },
            "lifestyle_recommendations": [
                "Continue current skincare routine",
                "Daily sun protection is essential",
                "Stay well hydrated",
                "Maintain balanced diet with antioxidants"
            ],
            "follow_up": "Annual skin check recommended for overall skin health",
            "confidence": "high",
            "reasoning": "Healthy skin requires only preventive maintenance care to preserve its current condition"
        }
    
    # For any other condition, this function should not be called - use question flow instead
    else:
        logging.error(f"❌ CRITICAL ERROR: generate_direct_treatment_for_simple_case called for non-healthy condition: '{diagnosis}'")
        raise ValueError(f"Direct treatment should only be used for healthy skin, not for: {diagnosis}")

async def generate_treatment_after_final_diagnosis(
    session: ChatbotSession,
    refined_diagnosis: Dict[str, Any]
) -> Dict[str, Any]:
    """Generate treatment recommendations after final diagnosis is determined."""
    from medgemma_pipeline import run_medgemma_analysis
    
    # Check if refined_diagnosis is a dictionary
    if not isinstance(refined_diagnosis, dict):
        logging.error(f"Cannot generate treatment. refined_diagnosis is not a dictionary: {type(refined_diagnosis)}")
        return {"error": "Invalid format for refined diagnosis."}

    # Check MedGemma availability
    medgemma_available = False
    try:
        import medgemma_pipeline
        medgemma_available = medgemma_pipeline.medgemma_pipe is not None
    except Exception as check_error:
        logging.warning(f"Error checking MedGemma availability: {check_error}")
        medgemma_available = False
    
    if not medgemma_available:
        logging.error("MedGemma pipeline not available for treatment generation.")
        return {"error": "MedGemma model not loaded"}

    try:
        # Extract final diagnosis details with multiple fallback paths for robustness
        final_diagnosis_obj = None
        final_condition = 'Unknown Condition'
        final_confidence = 'Unknown'
        final_reasoning = ''
        
        # Try different possible structures for diagnosis data
        if 'refined_diagnosis' in refined_diagnosis and isinstance(refined_diagnosis['refined_diagnosis'], dict):
            final_diagnosis_obj = refined_diagnosis['refined_diagnosis']
        elif 'primary_diagnosis' in refined_diagnosis and isinstance(refined_diagnosis['primary_diagnosis'], dict):
            final_diagnosis_obj = refined_diagnosis['primary_diagnosis']
        elif isinstance(refined_diagnosis, dict):
             # Fallback to using the root object if it contains diagnosis keys
            final_diagnosis_obj = refined_diagnosis

        if final_diagnosis_obj:
            final_condition = final_diagnosis_obj.get('condition', final_condition)
            final_confidence = final_diagnosis_obj.get('confidence', final_confidence)
            final_reasoning = final_diagnosis_obj.get('reasoning', final_diagnosis_obj.get('detailed_reasoning', final_reasoning))

        # Enhanced debugging
        print(f"🔍 TREATMENT CONTEXT DEBUG - refined_diagnosis keys: {list(refined_diagnosis.keys())}")
        print(f"🔍 TREATMENT CONTEXT DEBUG - final_condition: {final_condition}")
        print(f"🔍 TREATMENT CONTEXT DEBUG - final_confidence: {final_confidence}")
        
        # ✅ CRITICAL FIX: Rebuild the full context, including static pre-analysis data.
        # This mirrors the logic from `refine_diagnosis_only` to prevent context loss.
        static_context = ""
        try:
            from session_bridge import get_unified_session
            unified_session = get_unified_session(session.session_id)
            if unified_session and unified_session.pre_analysis_session and unified_session.pre_analysis_session.static_answers:
                static_parts = []
                for answer in unified_session.pre_analysis_session.static_answers:
                    answer_text = ", ".join(answer.answer) if isinstance(answer.answer, list) else str(answer.answer)
                    static_parts.append(f"Pre-analysis Q: {answer.question_id} - A: {answer_text}")
                static_context = "\n".join(static_parts)
        except Exception as static_error:
            logging.warning(f"Could not retrieve static context for treatment prompt: {static_error}")
        
        conversation_qa_string = session.get_conversation_context()
        
        combined_user_responses = ""
        if static_context:
            combined_user_responses += f"**Pre-Analysis Answers:**\n{static_context}\n\n"
        if conversation_qa_string:
            combined_user_responses += f"**Follow-up Questions:**\n{conversation_qa_string}"
        
        # ✅ CRITICAL FIX: Extract visual assessment data from initial diagnosis
        visual_assessment = ""
        severity_level = "Medium"  # Default
        
        try:
            # Get the initial diagnosis from session which contains visual analysis
            if hasattr(session, 'initial_diagnosis') and session.initial_diagnosis:
                initial_diag = session.initial_diagnosis
                
                # Extract visual key features
                if 'visual_key_features' in initial_diag:
                    visual_features = initial_diag['visual_key_features']
                    if isinstance(visual_features, list):
                        visual_assessment = "Visual Analysis: " + "; ".join(visual_features)
                    else:
                        visual_assessment = f"Visual Analysis: {visual_features}"
                
                # Extract severity from initial assessment
                if 'severity_assessment' in initial_diag and 'level' in initial_diag['severity_assessment']:
                    severity_level = initial_diag['severity_assessment']['level']
                    
                logging.info(f"✅ VISUAL DATA EXTRACTED: {visual_assessment[:100]}...")
                logging.info(f"✅ SEVERITY EXTRACTED: {severity_level}")
            else:
                logging.warning("❌ No initial diagnosis found in session - using default visual assessment")
        except Exception as visual_error:
            logging.error(f"❌ Failed to extract visual assessment: {visual_error}")
        
        # Prepare treatment context using the final diagnosis with ALL required parameters + VISUAL DATA
        treatment_context = {
            "diagnosis": final_condition,
            "confidence": final_confidence,
            "severity": severity_level,  # ✅ NOW USES ACTUAL SEVERITY FROM VISUAL ANALYSIS
            "visual_assessment": visual_assessment,  # ✅ NEW: Visual analysis from image
            "user_responses": combined_user_responses,
            "final_reasoning": final_reasoning,
            "age_considerations": "See patient context", # Generic placeholders, AI will extract from full context
            "allergy_restrictions": "See patient context",
            "patient_context": combined_user_responses
        }
        
        logging.info(f"Generating treatment for final diagnosis: {final_condition} (Confidence: {final_confidence})")
        
        # Use the MedGemma treatment pipeline
        
        treatment_result = await run_medgemma_analysis(
            session.image,
            'treatment',
            treatment_context
        )
        
        if treatment_result and 'error' not in treatment_result:
            logging.info("Treatment recommendations generated successfully after final diagnosis")
            return treatment_result
        else:
            error_msg = treatment_result.get('error', 'Unknown error') if treatment_result else 'No response'
            logging.error(f"Treatment generation failed: {error_msg}")
            return {"error": f"Treatment generation failed: {error_msg}"}
            
    except Exception as e:
        logging.error(f"Error generating treatment after final diagnosis: {e}")
        return {"error": str(e)}

def parse_chatbot_response(response_text: str) -> Optional[Dict[str, Any]]:
    """Parse JSON response from chatbot with robust error handling."""
    from debug_medgemma_response import save_simple_raw_response
    
    try:
        # Save raw response for debugging
        try:
            # from debug_medgemma_response import save_simple_raw_response
            save_simple_raw_response(response_text, "chatbot")
        except:
            pass
        
        # Clean response
        cleaned_text = response_text.strip()
        
        # Remove markdown code blocks
        if cleaned_text.startswith('```json'):
            cleaned_text = cleaned_text.replace('```json', '').replace('```', '').strip()
        
        # Extract JSON
        json_start = cleaned_text.find('{')
        json_end = cleaned_text.rfind('}') + 1
        
        if json_start != -1 and json_end > json_start:
            json_part = cleaned_text[json_start:json_end]
            
            try:
                return json.loads(json_part)
            except json.JSONDecodeError:
                # Try to fix common issues
                fixed_json = json_part
                
                # Handle incomplete JSON
                if fixed_json.count('{') > fixed_json.count('}'):
                    missing_braces = fixed_json.count('{') - fixed_json.count('}')
                    fixed_json += '}' * missing_braces
                
                # Handle incomplete strings
                if fixed_json.count('"') % 2 != 0:
                    fixed_json += '"'
                
                # --- Heuristic for missing commas between key-value pairs ---
                # This targets the common LLM error where a closing quote of a value
                # is immediately followed by a newline and then the opening quote of the next key,
                # without a comma in between.
                # Example: "value"\n    "next_key"  -> "value",\n    "next_key"
                fixed_json = re.sub(r'"\n(\s*)"', r'",\n\1"', fixed_json)
                
                return json.loads(fixed_json)
        
        return None
        
    except Exception as e:
        logging.error(f"Error parsing chatbot response: {e}")
        return None

# ✅ REMOVED: Old cache-based create_chatbot_session function
# Now using the memory-based version from chatbot_session_manager.py

# ✅ REMOVED: Old cache-based get_chatbot_session function
# Now using the memory-based version from chatbot_session_manager.py

# REMOVED: cleanup_old_sessions is now redundant, as Redis handles TTL expiration.

# API helper functions for integration
async def start_interactive_diagnosis(image: Image.Image, initial_diagnosis: Dict[str, Any], session_id: str = None) -> Dict[str, Any]:
    """Start an interactive diagnostic session."""
    
    if not session_id:
        session_id = generate_chatbot_session_id()  # Use utility function for consistent UUID generation
    
    # Create session
    session = create_chatbot_session(session_id, image, initial_diagnosis)
    
    # Generate initial questions
    questions_result = await generate_followup_questions(session)
    
    # ✅ NEW: Session is already stored in memory, no caching needed
    # Questions are preserved in session.question_history for the duration of the session
    logging.info(f"✅ MEMORY DEBUG: Session has {len(session.question_history)} questions in history")
    logging.info(f"✅ MEMORY DEBUG: Question history keys: {list(session.question_history.keys())}")
    
    if "error" in questions_result:
        return {
            "success": False,
            "error": questions_result["error"],
            "session_id": session_id
        }
    
    return {
        "success": True,
        "session_id": session_id,
        "questions": questions_result.get("questions", []),
        "reasoning": questions_result.get("reasoning", ""),
        "initial_diagnosis": initial_diagnosis
    }

async def continue_conversation_progressive(session_id: str, responses: List[Dict[str, Any]], image: Image.Image) -> Dict[str, Any]:
    """
    Continue conversation with progressive streaming approach.
    This is the main entry point for user responses.
    """
    session = get_chatbot_session(session_id)
    
    # ✅ DEBUG: Check what's in the retrieved session
    if session:
        logging.info(f"🔍 RETRIEVE DEBUG: Retrieved session has {len(session.question_history)} questions in history")
        logging.info(f"🔍 RETRIEVE DEBUG: Question history keys: {list(session.question_history.keys())}")
    
    if not session:
        return {"success": False, "error": "Session not found"}
    
    # CRITICAL FIX: Re-associate the original image with the session
    session.image = image
    
    # Add user responses using the new robust method
    # CRITICAL: Must add responses BEFORE clearing current_questions so question text lookup works
    for response in responses:
        session.add_user_response(response)

    # CRITICAL FIX: Clear current_questions after user responds to avoid showing old questions
    # The current_questions should only contain the active batch, not historical questions
    session.current_questions = []

    # ✅ NEW: Session is already in memory, no caching needed
    # User responses are now stored in session.question_history permanently
    
    # --- RESTRUCTURED State Machine Logic ---
    if session.flow_stage == "validation":
        # First response from user, transition to asking AI questions
        session.flow_stage = "ai_questions"
        
    if session.flow_stage == "ai_questions":
        # Generate the next batch of questions
        try:
            questions_result = await generate_followup_questions(session)
        except Exception as e:
            if "All questions answered, ready for refinement" in str(e):
                logging.info("Caught end-of-questions signal. Transitioning to diagnosis.")
                questions_result = {"questions": []} # Create an empty result to trigger completion logic
            else:
                raise # Re-raise other unexpected errors
                
        # ✅ NEW: Session already in memory, no caching needed
        
        # Check if the question batch is empty or if there was an error, which indicates completion
        if "error" in questions_result or not questions_result.get("questions"):
            logging.info("Question generation finished or failed. Transitioning to diagnosis.")
            session.flow_stage = "diagnosis"
            # CRITICAL FIX: Clear current_questions when transitioning to diagnosis phase
            session.current_questions = []
        else:
            # Still have questions, return them and respect the `is_final_batch` flag
            is_final_batch = questions_result.get("batch_info", {}).get("is_final", False)
            logging.info(f"✅ CHATBOT CONTINUE - Returning questions. Is final batch: {is_final_batch}")
            
            # If this is the final batch, we need to generate the refined diagnosis
            if is_final_batch:
                logging.info("🎯 CHATBOT CONTINUE - Final batch detected, generating refined diagnosis")
                diagnosis_result = await refine_diagnosis_only(session)
                
                if "error" not in diagnosis_result:
                    # Store refined diagnosis in session
                    session.refined_diagnosis = diagnosis_result["refined_diagnosis"]
                    session.conversation_history.append({
                        "type": "refined_diagnosis",
                        "content": diagnosis_result["refined_diagnosis"],
                        "timestamp": datetime.now().isoformat()
                    })
                    session.flow_stage = "treatment"  # Ready for treatment
                    
                    return {
                        "success": True,
                        "session_id": session_id,
                        "questions": questions_result.get("questions", []),
                        "reasoning": questions_result.get("reasoning", ""),
                        "conversation_complete": True,
                        "refined_diagnosis": diagnosis_result["refined_diagnosis"],
                        "responses_so_far": len(session.conversation_history)
                    }
                else:
                    logging.error(f"❌ CHATBOT CONTINUE - Diagnosis generation failed: {diagnosis_result.get('error')}")
                    return {
                        "success": False,
                        "error": diagnosis_result.get("error", "Failed to generate refined diagnosis"),
                        "session_id": session_id
                    }
            else:
                return {
                    "success": True,
                    "session_id": session_id,
                    "questions": questions_result.get("questions", []),
                    "reasoning": questions_result.get("reasoning", ""),
                    "conversation_complete": False,
                    "responses_so_far": len(session.conversation_history)
                }

    if session.flow_stage == "diagnosis":
        # Generate diagnosis
        diagnosis_result = await refine_diagnosis_only(session)
        
        if "error" in diagnosis_result:
            return {
                "success": False,
                "error": diagnosis_result["error"],
                "session_id": session_id
            }
        
        # Store refined diagnosis in session
        session.refined_diagnosis = diagnosis_result["refined_diagnosis"]
        session.conversation_history.append({
            "type": "refined_diagnosis",
            "content": diagnosis_result["refined_diagnosis"],
            "timestamp": datetime.now().isoformat()
        })
        
        session.flow_stage = "treatment" # Ready for treatment

        # ✅ FIXED: Keep session in memory for treatment phase
        # Session will be cleaned up after treatment is complete
        
        return {
            "success": True,
            "session_id": session_id,
            "conversation_complete": True,
            "refined_diagnosis": diagnosis_result["refined_diagnosis"],
            "conversation_history": session.conversation_history,
            "progressive_mode": True
        }
        
    # Default return if something goes wrong
    return {"success": False, "error": "Invalid flow stage", "session_id": session_id}

async def refine_diagnosis_only(session: ChatbotSession) -> Dict[str, Any]:
    """
    Refine diagnosis only without generating treatment.
    This is the first part of the progressive streaming approach.
    """
    from medgemma_pipeline import run_medgemma_analysis
    
    # Check MedGemma availability
    medgemma_available = False
    try:
        import medgemma_pipeline
        medgemma_available = medgemma_pipeline.medgemma_pipe is not None
    except Exception as check_error:
        logging.warning(f"Error checking MedGemma availability: {check_error}")
        medgemma_available = False
    
    if not medgemma_available:
        logging.error("MedGemma pipeline not available for diagnosis refinement.")
        return {"error": "MedGemma model not loaded"}

    try:
        # Extract diagnosis data with defensive programming
        initial_diag_details = session.initial_diagnosis or {}
        primary_diag_info = initial_diag_details.get('primary_diagnosis', {})
        critical_review_info = initial_diag_details.get('critical_review_of_initial_ai', {})
        
        primary_diagnosis = primary_diag_info.get('condition', 'Unknown')
        confidence = primary_diag_info.get('confidence', 'N/A')
        differential_diagnoses = critical_review_info.get('refined_differential_diagnoses', [])
        
        # NO FALLBACK - Missing diagnosis is a critical error
        if not primary_diagnosis or primary_diagnosis == 'Unknown':
            logging.error(f"❌ NO PRIMARY DIAGNOSIS: Session {session.session_id} missing diagnosis - cannot generate treatment")
            raise ValueError(f"Session {session.session_id} has no primary diagnosis. Cannot generate treatment without diagnosis.")
            
        # CRITICAL DEBUG: Log what we're actually working with
        logging.info(f"🔍 DIAGNOSIS REFINEMENT DEBUG - session.initial_diagnosis: {session.initial_diagnosis}")
        logging.info(f"🔍 DIAGNOSIS REFINEMENT DEBUG - primary_diagnosis: {primary_diagnosis}")
        logging.info(f"🔍 DIAGNOSIS REFINEMENT DEBUG - differential_diagnoses: {differential_diagnoses}")
        logging.info(f"🔍 DIAGNOSIS REFINEMENT DEBUG - confidence: {confidence}")
        
        # Build adaptive refinement prompt focused on diagnosis only
        conversation_context = session.get_conversation_context()
        
        # ✅ GAP FIX 1: Get static pre-analysis context from session bridge
        static_context = ""
        try:
            from session_bridge import get_unified_session
            unified_session = get_unified_session(session.session_id)
            if unified_session and unified_session.pre_analysis_session and unified_session.pre_analysis_session.static_answers:
                static_parts = []
                for answer in unified_session.pre_analysis_session.static_answers:
                    answer_text = ", ".join(answer.answer) if isinstance(answer.answer, list) else str(answer.answer)
                    static_parts.append(f"Pre-analysis Q: {answer.question_id} - A: {answer_text}")
                static_context = "\n".join(static_parts)
                logging.info(f"✅ DIAGNOSIS CONTEXT - Found {len(unified_session.pre_analysis_session.static_answers)} static answers from pre-analysis")
        except Exception as static_error:
            logging.warning(f"Could not retrieve static context: {static_error}")
        
        # ✅ GAP FIX 2: Combine both static and chatbot contexts
        combined_user_responses = ""
        if static_context:
            combined_user_responses += f"**Pre-Analysis Answers:**\n{static_context}\n\n"
        
        # Use the robust get_conversation_context method to get the Q&A string
        conversation_qa_string = session.get_conversation_context()
        if conversation_qa_string:
            combined_user_responses += f"**Follow-up Questions:**\n{conversation_qa_string}"
        else:
            combined_user_responses += "**Follow-up Questions:** No additional questions answered yet."
        
        # CRITICAL DEBUG: Log the conversation context being passed to diagnosis
        logging.info(f"🔍 DIAGNOSIS CONTEXT DEBUG - conversation_context length: {len(conversation_qa_string)}")
        logging.info(f"🔍 DIAGNOSIS CONTEXT DEBUG - static_context length: {len(static_context)}")
        logging.info(f"🔍 DIAGNOSIS CONTEXT DEBUG - combined_user_responses length: {len(combined_user_responses)}")
        logging.info(f"🔍 DIAGNOSIS CONTEXT DEBUG - conversation_history entries: {len(session.conversation_history)}")
        
        # Use proper context format for run_medgemma_analysis (not hardcoded prompt)
        diagnosis_context = {
            "differential_diagnoses": ', '.join(differential_diagnoses),
            "user_responses": combined_user_responses,
            "primary_diagnosis": primary_diagnosis
        }
        
        # CRITICAL DEBUG: Log the diagnosis context being passed
        logging.info(f"🔍 DIAGNOSIS CONTEXT DEBUG - diagnosis_context: {diagnosis_context}")
        
        # --- SAVE COMPLETE CONTEXT FLOW TO FILE FOR REVIEW ---
        try:
            from debug_medgemma_response import save_context_flow
            save_context_flow(
                context_type='diagnosis_refinement',
                context_data=diagnosis_context,
                session_id=session.session_id
            )
        except Exception as e:
            logging.error(f"❌ Failed to save context flow for diagnosis refinement: {e}")
        
        
        logging.info("Generating refined diagnosis only (progressive mode)")
        
        diagnosis_result = await run_medgemma_analysis(
            session.image,
            'diagnosis',  # Use diagnosis prompt type from JSON_PROMPTS
            diagnosis_context
        )
        
        if diagnosis_result and 'error' not in diagnosis_result:
            # Parse and validate the diagnosis result
            try:
                # The result for 'diagnosis' prompt should be a dictionary.
                # If it's a list, we take the first element.
                if isinstance(diagnosis_result, list) and diagnosis_result:
                    refined_diagnosis = diagnosis_result[0]
                else:
                    refined_diagnosis = diagnosis_result

                # Ensure we have a dictionary before proceeding
                if not isinstance(refined_diagnosis, dict):
                    raise TypeError(f"Parsed diagnosis is not a dictionary, but {type(refined_diagnosis)}")

                logging.info("Progressive diagnosis refinement completed successfully")
                return {"refined_diagnosis": refined_diagnosis}
                
            except (Exception, TypeError) as parse_error:
                logging.error(f"Failed to parse or validate diagnosis result: {parse_error}")
                return {"error": f"Failed to parse diagnosis: {parse_error}"}
        else:
            error_msg = diagnosis_result.get("error", "Unknown error") if diagnosis_result else "No response"
            logging.error(f"Diagnosis refinement failed: {error_msg}")
            return {"error": f"Diagnosis refinement failed: {error_msg}"}
            
    except Exception as e:
        logging.error(f"Error in progressive diagnosis refinement: {e}")
        return {"error": str(e)} 

async def validate_user_diagnosis(session: ChatbotSession, user_agrees: bool, user_correction: Optional[str] = None) -> Dict[str, Any]:
    """
    Validate user agreement with initial diagnosis before proceeding with questions.
    
    Args:
        session: The chatbot session
        user_agrees: Whether user agrees with the diagnosis
        user_correction: User's corrected diagnosis if they disagree
        
    Returns:
        Dict with validation result and next steps
    """
    try:
        if user_agrees:
            # User agrees, proceed with normal question flow
            session.conversation_history.append({
                "type": "diagnosis_validation",
                "agreed": True,
                "timestamp": datetime.now().isoformat()
            })
            
            # Generate initial batch of questions
            questions_result = await generate_followup_questions(session)
            
            return {
                "success": True,
                "agreed": True,
                "questions": questions_result.get("questions", []) if questions_result else [],
                "reasoning": questions_result.get("reasoning", "") if questions_result else "",
                "message": "Diagnosis confirmed. Starting question flow."
            }
        else:
            # User disagrees, update diagnosis and generate new questions
            if user_correction:
                # Update the diagnosis with user's correction
                session.initial_diagnosis["condition"] = user_correction
                session.initial_diagnosis["user_corrected"] = True
                session.initial_diagnosis["original_diagnosis"] = session.initial_diagnosis.get("condition", "")
                
                session.conversation_history.append({
                    "type": "diagnosis_validation",
                    "agreed": False,
                    "correction": user_correction,
                    "timestamp": datetime.now().isoformat()
                })
                
                # Generate new questions based on corrected diagnosis
                questions_result = await generate_followup_questions(session)
                
                return {
                    "success": True,
                    "agreed": False,
                    "corrected_diagnosis": user_correction,
                    "questions": questions_result.get("questions", []) if questions_result else [],
                    "reasoning": questions_result.get("reasoning", "") if questions_result else "",
                    "message": f"Diagnosis updated to {user_correction}. Starting new question flow."
                }
            else:
                # User disagrees but provided no correction, ask for clarification
                return {
                    "success": True,
                    "agreed": False,
                    "needs_correction": True,
                    "message": "Please provide your corrected diagnosis to proceed."
                }
    except Exception as e:
        logging.error(f"Error in validate_user_diagnosis: {str(e)}")
        return {
            "success": False,
            "error": f"Failed to validate diagnosis: {str(e)}"
        }
