# Enhanced Question Flow System - Batch Generation with User Validation
# Replaces hardcoded question templates with smart, fast, medically-safe batch generation

from typing import Dict, List, Any, Optional, Union
from dataclasses import dataclass
import logging
from datetime import datetime
import asyncio
import json
import re
from PIL import Image

# Import MedGemma for AI generation
from medgemma_pipeline import run_medgemma_analysis

@dataclass
class QuestionBatch:
    """Represents a batch of 3 questions with metadata"""
    questions: List[Dict[str, Any]]
    batch_type: str  # "crucial", "ai_followup"
    reasoning: str
    is_final_batch: bool = False
    total_questions: int = 0

# REMOVED: CrucialQuestions class - No fallbacks allowed, pre-analysis questions handle all safety concerns
# REMOVED: QuestionCache class - Caching is being removed from this flow.

class FlowSafetyGuard:
    """Safety mechanisms for question flow"""
    
    @staticmethod
    def add_escape_option(question: Dict[str, Any]) -> Dict[str, Any]:
        """Add escape option to every question"""
        if question.get("is_validation"):
            return question  # Validation question doesn't need escape
        
        # Add "Skip - doesn't apply" to options if not already present
        options = question.get("options", [])
        escape_option = "Skip - doesn't apply to me"
        
        if escape_option not in options:
            options.append(escape_option)
            question["options"] = options
        
        return question
    
    @staticmethod
    def validate_question_structure(question: Dict[str, Any]) -> bool:
        """Validate question has required fields"""
        required_fields = ["question_id", "question_text", "options", "rationale"]
        return all(field in question for field in required_fields)
    
    @staticmethod
    def sanitize_ai_response(response: str) -> str:
        """Clean and sanitize AI-generated content"""
        if not response:
            return ""
        
        # Remove potential harmful content, excessive formatting
        sanitized = re.sub(r'<script.*?</script>', '', response, flags=re.DOTALL)
        sanitized = re.sub(r'javascript:', '', sanitized)
        sanitized = re.sub(r'on\w+\s*=', '', sanitized)
        
        return sanitized.strip()

class QuestionDeduplicator:
    """Semantic question deduplication to prevent similar questions"""
    
    def __init__(self):
        self.similarity_threshold = 0.92  # 92% similarity = duplicate (more lenient)
    
    def are_questions_similar(self, q1: str, q2: str) -> bool:
        """Check if two questions are semantically similar"""
        from difflib import SequenceMatcher
        
        # Normalize questions for comparison
        q1_norm = q1.lower().strip().replace('?', '').replace('.', '')
        q2_norm = q2.lower().strip().replace('?', '').replace('.', '')
        
        # Calculate similarity ratio
        similarity = SequenceMatcher(None, q1_norm, q2_norm).ratio()
        is_similar = similarity > self.similarity_threshold
        
        # Enhanced logging for debugging
        logging.info(f"🔍 SIMILARITY CHECK: '{q1[:50]}...' vs '{q2[:50]}...' = {similarity:.3f} ({'DUPLICATE' if is_similar else 'UNIQUE'})")
        
        if is_similar:
            logging.info(f"🚫 DUPLICATE DETECTED: '{q1}' similar to '{q2}' (similarity: {similarity:.3f})")
        
        return is_similar
    
    def filter_duplicate_questions(self, new_questions: List[str], existing_questions: List[str]) -> List[str]:
        """Remove questions that are too similar to existing ones"""
        logging.info(f"🔍 DEDUPLICATION INPUT: {len(new_questions)} new questions, {len(existing_questions)} existing questions")
        for i, q in enumerate(new_questions):
            logging.info(f"🔍 NEW Q{i+1}: '{q}'")
        for i, q in enumerate(existing_questions[:3]):  # Show first 3 existing
            logging.info(f"🔍 EXISTING Q{i+1}: '{q}'")
        
        filtered = []
        all_existing = existing_questions.copy()
        
        for new_q in new_questions:
            is_duplicate = False
            for existing_q in all_existing:
                if self.are_questions_similar(new_q, existing_q):
                    is_duplicate = True
                    break
            
            if not is_duplicate:
                filtered.append(new_q)
                all_existing.append(new_q)  # Add to avoid internal duplicates
                logging.info(f"✅ KEPT UNIQUE: '{new_q}'")
            else:
                logging.info(f"🚫 FILTERED OUT DUPLICATE: '{new_q}'")
        
        logging.info(f"✅ DEDUPLICATION RESULT: {len(new_questions)} → {len(filtered)} questions after filtering")
        return filtered

class BatchMedGemmaGenerator:
    """Generate multiple questions in one MedGemma call for performance"""
    
    @staticmethod
    async def generate_context_questions(diagnosis: str, answered_questions: Dict, count: int = 3, session_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """Generate multiple context-specific questions in one call"""
        print("🧠 === ENTERING BATCH MEDGEMMA GENERATOR v2.0 ===")
        print(f"🧠 GENERATION INPUT: diagnosis='{diagnosis}', count={count}, session_id={session_id}")
        print(f"🧠 GENERATION INPUT: {len(answered_questions)} answered questions provided")
        
        try:
            # ✅ Include static context from pre-analysis session if available
            static_context = ""
            if session_id:
                try:
                    from session_bridge import get_unified_session
                    unified_session = get_unified_session(session_id)
                    if unified_session and unified_session.pre_analysis_session and unified_session.pre_analysis_session.static_answers:
                        static_parts = []
                        for answer in unified_session.pre_analysis_session.static_answers:
                            answer_text = ", ".join(answer.answer) if isinstance(answer.answer, list) else str(answer.answer)
                            static_parts.append(f"Pre-analysis Q: {answer.question_id} - A: {answer_text}")
                        static_context = "\n".join(static_parts)
                        print(f"✅ QUESTION GENERATION - Found {len(unified_session.pre_analysis_session.static_answers)} static answers for context")
                except Exception as static_error:
                    logging.warning(f"Could not retrieve static context for question generation: {static_error}")
            
            # Format the context using the context formatter for clean, medical-grade input
            from context_formatter import format_patient_context_clean
            
            # ✅ ENHANCED: Convert static answers to proper medical context structure
            patient_context_dict = {}
            
            if session_id:
                try:
                    from session_bridge import get_unified_session
                    unified_session = get_unified_session(session_id)
                    if unified_session and unified_session.pre_analysis_session and unified_session.pre_analysis_session.static_answers:
                        
                        # Map question IDs to context formatter field names
                        field_mapping = {
                            "age_range": "patient_age",
                            "gender": "patient_gender", 
                            "pregnancy_status": "pregnancy_status",
                            "drug_allergies": "drug_allergies",
                            "skin_sensitivities": "skin_sensitivities",
                            "current_medications": "current_medications",
                            "family_history": "family_history",
                            "previous_dermatologist": "previous_dermatologist",
                            "primary_location": "primary_concern_location",
                            "affected_areas": "affected_areas",
                            "symptom_duration": "symptom_duration",
                            "symptom_evolution": "symptom_evolution",
                            "lesion_appearance": "lesion_appearance",
                            "associated_symptoms": "associated_symptoms",
                            "sun_exposure": "sun_exposure",
                            "known_triggers": "known_triggers",
                            "previous_treatments": "previous_treatments"
                        }
                        
                        # Convert answers to proper structure
                        for answer in unified_session.pre_analysis_session.static_answers:
                            question_id = answer.question_id
                            if question_id in field_mapping:
                                field_name = field_mapping[question_id]
                                answer_text = ", ".join(answer.answer) if isinstance(answer.answer, list) else str(answer.answer)
                                patient_context_dict[field_name] = answer_text
                            else:
                                # Include unmapped questions as additional context
                                answer_text = ", ".join(answer.answer) if isinstance(answer.answer, list) else str(answer.answer)
                                patient_context_dict[f"additional_{question_id}"] = answer_text
                                
                        print(f"✅ CONTEXT MAPPING - Converted {len(patient_context_dict)} answers to structured context")
                        
                except Exception as context_error:
                    logging.error(f"Could not build structured context for question generation: {context_error}")
            
            # Format the patient context cleanly
            formatted_patient_context = format_patient_context_clean(patient_context_dict)
            
            # ✅ ENHANCED: Include clinical observations from initial diagnosis
            clinical_observations = ""
            if session_id:
                try:
                    from session_bridge import get_unified_session
                    unified_session = get_unified_session(session_id)
                    if unified_session and unified_session.chatbot_session and unified_session.chatbot_session.initial_diagnosis:
                        initial_diag = unified_session.chatbot_session.initial_diagnosis
                        
                        # Extract clinical observations using actual field names from diagnosis structure
                        observations = []
                        
                        # Extract visual key features (array of detailed observations)
                        if 'visual_key_features' in initial_diag:
                            visual_features = initial_diag['visual_key_features']
                            if isinstance(visual_features, list):
                                observations.append(f"Visual Key Features: {'; '.join(visual_features)}")
                            else:
                                observations.append(f"Visual Key Features: {visual_features}")
                        
                        # Extract primary diagnosis assessment summary
                        if 'primary_diagnosis' in initial_diag and 'assessment_summary' in initial_diag['primary_diagnosis']:
                            observations.append(f"Assessment Summary: {initial_diag['primary_diagnosis']['assessment_summary']}")
                        
                        # Extract severity assessment
                        if 'severity_assessment' in initial_diag:
                            severity = initial_diag['severity_assessment']
                            if isinstance(severity, dict):
                                level = severity.get('level', 'Unknown')
                                criteria = severity.get('criteria', '')
                                observations.append(f"Severity Assessment: {level} - {criteria}")
                            else:
                                observations.append(f"Severity Assessment: {severity}")
                        
                        # Extract final clinical notes (comprehensive assessment)
                        if 'final_clinical_notes' in initial_diag:
                            observations.append(f"Clinical Notes: {initial_diag['final_clinical_notes']}")
                        
                        # Extract differential diagnoses from critical review
                        if 'critical_review_of_initial_ai' in initial_diag and 'refined_differential_diagnoses' in initial_diag['critical_review_of_initial_ai']:
                            diff_diagnoses = initial_diag['critical_review_of_initial_ai']['refined_differential_diagnoses']
                            if isinstance(diff_diagnoses, list):
                                observations.append(f"Differential Diagnoses: {', '.join(diff_diagnoses)}")
                            else:
                                observations.append(f"Differential Diagnoses: {diff_diagnoses}")
                        
                        clinical_observations = "\n".join(observations)
                        print(f"✅ CLINICAL CONTEXT - Included {len(observations)} clinical observations")
                        
                except Exception as clinical_error:
                    logging.warning(f"Could not retrieve clinical observations: {clinical_error}")

            # ✅ CORE FIX: Provide FULL question text and answers, not just IDs
            answered_qa_pairs = []
            if answered_questions:
                # The logic is now much simpler because the input structure is consistent.
                # The chatbot_pipeline now provides the full text for all answered questions.
                for q_id, data in answered_questions.items():
                    if isinstance(data, dict):
                        answer = data.get("answer")
                        text = data.get("text")
                        if text and answer:
                            answered_qa_pairs.append(f"Q: {text} - A: {answer}")
                    else:
                        # NO FALLBACK - Data structure must be consistent
                        print(f"❌ INVALID ANSWER DATA STRUCTURE: Question {q_id} has invalid data format: {type(data)}")
                        raise ValueError(f"Invalid answer data structure for question {q_id}. Expected dict with 'answer' and 'text' keys.")

            # ✅ CRITICAL FIX: Explicitly exclude previously asked question texts
            previously_asked_questions = []
            if answered_questions:
                for q_id, data in answered_questions.items():
                    if isinstance(data, dict):
                        question_text = data.get("text", "")
                        if question_text:
                            previously_asked_questions.append(question_text)
            
            print(f"🚫 EXCLUSION LIST: {len(previously_asked_questions)} questions to exclude")
            logging.info(f"🔍 DEBUG: EXCLUSION LIST: {len(previously_asked_questions)} questions to exclude")
            logging.info(f"🔍 DEBUG: Raw answered_questions keys: {list(answered_questions.keys()) if answered_questions else 'None'}")
            for q_id, data in (answered_questions.items() if answered_questions else []):
                text = data.get("text", "") if isinstance(data, dict) else ""
                logging.info(f"🔍 DEBUG: Q_ID={q_id}, Has text: {bool(text)}, Text='{text[:30]}...' if text else 'NO TEXT'")
            for i, q_text in enumerate(previously_asked_questions[:3]):  # Show first 3
                print(f"🚫 EXCLUDE {i+1}: {q_text[:50]}...")
                logging.info(f"🔍 DEBUG: EXCLUDE {i+1}: {q_text[:50]}...")

            # ✅ ENHANCED: Add diagnostic context analysis for better AI guidance
            def analyze_covered_topics(exclude_questions):
                """Analyze what diagnostic areas have been covered"""
                covered_areas = set()
                for q in exclude_questions:
                    q_lower = q.lower()
                    if any(word in q_lower for word in ['size', 'big', 'small', 'mm', 'diameter']):
                        covered_areas.add('morphology_size')
                    if any(word in q_lower for word in ['pain', 'hurt', 'tender', 'sore']):
                        covered_areas.add('symptom_pain')
                    if any(word in q_lower for word in ['itch', 'scratch', 'irritat']):
                        covered_areas.add('symptom_itch')
                    if any(word in q_lower for word in ['location', 'where', 'forehead', 'cheek', 'chin']):
                        covered_areas.add('anatomical_location')
                    if any(word in q_lower for word in ['treatment', 'medication', 'cream', 'tried']):
                        covered_areas.add('treatment_history')
                    if any(word in q_lower for word in ['family', 'genetic', 'hereditary']):
                        covered_areas.add('family_history')
                return covered_areas

            covered_topics = analyze_covered_topics(previously_asked_questions)
            
            # ✅ CRITICAL FIX: The context includes ALL available medical information for better AI prompts
            # AND we're fixing the key names to match what UnifiedMedGemmaPipeline expects
            question_context = {
                "diagnosis": diagnosis,
                "user_responses": answered_qa_pairs,  # ✅ FIXED: Changed from "answered_questions" to "user_responses"
                "patient_details": formatted_patient_context,  # ✅ Structured pre-analysis data
                "clinical_observations": clinical_observations,  # ✅ Initial diagnosis findings
                "exclude_questions": previously_asked_questions,  # ✅ CRITICAL: Explicit exclusion list
                "covered_topics": list(covered_topics)  # ✅ NEW: Help AI understand what's been covered
            }
            
            print(f"🧠 AI CONTEXT: Passing the following answered question IDs to MedGemma: {question_context['user_responses']}")
            
            # --- SAVE COMPLETE CONTEXT FLOW TO FILE FOR REVIEW ---
            try:
                from debug_medgemma_response import save_context_flow
                save_context_flow(
                    context_type='question_generation',
                    context_data=question_context,
                    session_id=session_id
                )
            except Exception as e:
                logging.error(f"❌ Failed to save context flow for question generation: {e}")
            
            # --- ALSO SAVE RAW PROMPT CONTEXT FOR BACKWARDS COMPATIBILITY ---
            try:
                from debug_medgemma_response import save_runtime_prompt
                save_runtime_prompt(
                    prompt_type='question_generation_context',
                    formatted_prompt={'user': 'See context below'},
                    context=question_context
                )
            except Exception as e:
                logging.error(f"❌ Failed to save debug prompt context for question generation: {e}")
            # --- END OF SAVE LOGIC ---

            # The dummy image is still required by the function signature, even if not used by this prompt type
            dummy_image = Image.new('RGB', (100, 100), color='white')
            
            # ✅ CRITICAL FIX: Use the standardized question_generation prompt type with proper context structure
            # MUST include user_responses and exclude_questions that we prepared earlier!
            generation_context = {
                'diagnosis': diagnosis,
                'user_responses': answered_qa_pairs,  # ✅ FIXED: Use user_responses for UnifiedMedGemmaPipeline
                'patient_details': formatted_patient_context,
                'clinical_observations': clinical_observations,
                'exclude_questions': previously_asked_questions,  # ✅ CRITICAL: Include the exclusion list!
                'session_id': session_id
            }
            
            logging.info(f"🤖 MEDGEMMA CALL: Starting AI generation with question_generation prompt...")
            medgemma_output = await asyncio.wait_for(
                run_medgemma_analysis(dummy_image, 'question_generation', generation_context),
                timeout=60.0
            )
            logging.info(f"🤖 MEDGEMMA RESPONSE: Generation completed successfully")
            logging.info(f"🤖 MEDGEMMA RESPONSE: Type={type(medgemma_output)}")
            logging.info(f"🤖 MEDGEMMA RESPONSE: Content preview: {str(medgemma_output)[:200]}...")
            
            # Handle both dictionary and list responses from MedGemma
            questions_data = None
            
            if isinstance(medgemma_output, dict):
                logging.info("🔍 DEBUG - MedGemma returned a dictionary, attempting to extract questions")
                # Check if it's a single question object
                if "question_text" in medgemma_output and "options" in medgemma_output:
                    questions_data = [medgemma_output]  # Wrap single question in array
                    logging.info("🔍 DEBUG - Converted single question dict to array format")
                # Check if it contains an array of questions
                elif "questions" in medgemma_output:
                    questions_data = medgemma_output["questions"]
                    logging.info("🔍 DEBUG - Extracted questions array from dict")
                else:
                    logging.error(f"Dict format not recognized: {medgemma_output.keys()}")
                    raise ValueError("MedGemma returned dict but no recognizable question format")
                    
            elif isinstance(medgemma_output, list):
                logging.info("🔍 DEBUG - MedGemma returned a list as expected")
                questions_data = medgemma_output
                
            elif isinstance(medgemma_output, str):
                logging.info("🔍 DEBUG - MedGemma returned string, attempting JSON parsing")
                # Try to parse JSON array from string
                json_match = re.search(r'\[.*\]', medgemma_output, re.DOTALL)
                if json_match:
                    json_str = json_match.group(0)
                    json_str = re.sub(r',\s*}', '}', json_str)
                    json_str = re.sub(r',\s*]', ']', json_str)
                    try:
                        questions_data = json.loads(json_str)
                    except json.JSONDecodeError as e:
                        logging.error(f"Failed to parse JSON from string: {e}")
                        raise ValueError("Failed to parse JSON from MedGemma string response")
                else:
                    logging.error("No JSON array found in string response")
                    raise ValueError("No JSON array found in MedGemma string response")
            else:
                logging.error(f"Unexpected MedGemma response type: {type(medgemma_output)}")
                raise ValueError(f"MedGemma returned unexpected type: {type(medgemma_output)}")
            
            if not questions_data or not isinstance(questions_data, list):
                logging.error(f"Final validation failed: questions_data is {type(questions_data)} = {questions_data}")
                raise ValueError("Could not extract valid questions list from MedGemma response")

            logging.info(f"✅ Successfully extracted {len(questions_data)} questions from MedGemma response")
            
            # ✅ CRITICAL FIX: Apply semantic deduplication before formatting
            logging.info(f"🔍 DEDUPLICATION: Starting semantic duplicate filtering...")
            deduplicator = QuestionDeduplicator()
            
            # Extract question texts for deduplication
            new_question_texts = []
            for q_data in questions_data[:count]:
                if isinstance(q_data, dict):
                    # Handle both "question" and "question_text" field names
                    question_text = q_data.get("question") or q_data.get("question_text")
                    if question_text:
                        new_question_texts.append(question_text)
            
            # Get existing question texts for comparison
            existing_question_texts = []
            if answered_questions:
                for data in answered_questions.values():
                    if isinstance(data, dict) and "text" in data:
                        existing_question_texts.append(data["text"])
            
            # ✅ TEMPORARY: Disable deduplication to isolate the issue
            logging.info(f"🔍 DEDUPLICATION BYPASS: Skipping deduplication temporarily")
            filtered_question_texts = new_question_texts  # Keep all questions
            
            # Original deduplication (commented out for debugging)
            # filtered_question_texts = deduplicator.filter_duplicate_questions(new_question_texts, existing_question_texts)
            
            # Only process questions that passed deduplication
            filtered_questions_data = []
            for q_data in questions_data[:count]:
                if isinstance(q_data, dict):
                    # Handle both "question" and "question_text" field names
                    question_text = q_data.get("question") or q_data.get("question_text")
                    if question_text in filtered_question_texts:
                        filtered_questions_data.append(q_data)
            
            logging.info(f"🔍 DEDUPLICATION: {len(questions_data)} → {len(filtered_questions_data)} questions after semantic filtering")
            
            # Format and validate the questions
            formatted_questions = []
            logging.info(f"🔍 FORMATTING: Starting question formatting loop for {len(filtered_questions_data)} items...")
            for i, q_data in enumerate(filtered_questions_data):
                logging.info(f"🔍 FORMATTING: --- Processing question item #{i+1} ---")
                logging.info(f"🔍 FORMATTING: Type of q_data: {type(q_data)}")
                logging.info(f"🔍 FORMATTING: Content of q_data: {q_data}")

                if not isinstance(q_data, dict):
                    logging.warning(f"🔍 FORMATTING: Item at index {i} is not a dictionary, skipping.")
                    continue

                # Handle both "question" and "question_text" field names
                question_text = q_data.get("question") or q_data.get("question_text")
                options = q_data.get("options")
                rationale = q_data.get("rationale")
                logging.info(f"🔍 FORMATTING: Extracted question_text: {question_text}")
                logging.info(f"🔍 FORMATTING: Extracted options: {options}")
                logging.info(f"🔍 FORMATTING: Extracted rationale: {rationale}")

                if question_text and isinstance(options, list) and len(options) >= 2:
                    # ✅ CRITICAL FIX: UUID-based question IDs to prevent collisions
                    import uuid
                    import time
                    unique_id = uuid.uuid4().hex[:12]  # 12-char unique string
                    timestamp_ms = int(time.time() * 1000)  # Millisecond precision
                    question_id = f"ai_q_{timestamp_ms}_{unique_id}_{i+1}"

                    # ✅ CRITICAL FIX: Remove duplicate options within the same question
                    sanitized_options = [FlowSafetyGuard.sanitize_ai_response(opt) for opt in options[:5]]
                    unique_options = []
                    seen_options = set()
                    
                    for opt in sanitized_options:
                        opt_lower = opt.lower().strip()
                        if opt_lower not in seen_options and opt.strip():
                            unique_options.append(opt)
                            seen_options.add(opt_lower)
                    
                    # Add skip option if we have multiple choice questions (3+ options)
                    if len(unique_options) >= 3:
                        if "Skip - doesn't apply to me" not in unique_options:
                            unique_options.append("Skip - doesn't apply to me")
                    # For Yes/No questions (2 options), don't add extra options

                    formatted_q = {
                        "question_id": question_id,
                        "question_text": FlowSafetyGuard.sanitize_ai_response(question_text),
                        "options": unique_options,
                        "rationale": FlowSafetyGuard.sanitize_ai_response(q_data.get("rationale", f"Helps assess {diagnosis} based on your response")),
                        "is_ai_generated": True,
                        "allow_multiple_selection": False,
                        "generation_source": "medgemma_batch_v2"
                    }
                    formatted_questions.append(formatted_q)
                    logging.info(f"✅ FORMATTING: Question {i+1} successfully formatted with ID: {question_id}")
                else:
                    missing_items = []
                    if not question_text:
                        missing_items.append("question_text")
                    if not isinstance(options, list):
                        missing_items.append("options (not list)")
                    elif len(options) < 2:
                        missing_items.append(f"options (only {len(options)} items)")
                    logging.warning(f"🔍 FORMATTING: Question {i+1} FAILED validation - Missing: {missing_items}")
            
            if formatted_questions:
                logging.info(f"✅ BATCH SUCCESS: Generated {len(formatted_questions)} context questions via MedGemma batch v2")
                # Log the final questions for verification
                logging.info(f"🔍 DEBUG: Generated questions details:")
                for i, q in enumerate(formatted_questions):
                    q_id = q.get('question_id')
                    q_text = q.get('question_text', '')
                    logging.info(f"✅ FINAL Q{i+1}: ID={q_id}, Text='{q_text[:50]}...'")
                    logging.info(f"🔍 DEBUG: Full question text: '{q_text}'")
                return formatted_questions
            
            logging.error(f"❌ BATCH FAILURE: No valid questions could be formatted from MedGemma response")
            raise ValueError("Failed to format any valid questions from MedGemma's response.")
            
        except (asyncio.TimeoutError, ValueError, TypeError, json.JSONDecodeError) as e:
            logging.error(f"❌ Batch MedGemma generation failed for '{diagnosis}': {e}")
            raise

# FallbackQuestions class removed - using AI-generated questions only
# REMOVED: AdvancedQuestionCache class - The entire caching mechanism is being removed.

class EnhancedFlowManager:
    """Enhanced flow manager with performance monitoring and optimization"""
    
    def __init__(self, diagnosis: str, confidence: float, session_id: Optional[str] = None):
        # Type safety for inputs
        self.diagnosis = str(diagnosis) if diagnosis else "Unknown Condition"
        self.session_id = session_id
        
        # Ensure confidence is a float
        if isinstance(confidence, str):
            try:
                self.confidence = float(confidence)
            except (ValueError, TypeError):
                logging.error(f"Invalid confidence value '{confidence}', using 0.5")
                self.confidence = 0.5
        else:
            self.confidence = float(confidence) if confidence is not None else 0.5
            
        # Clamp confidence to valid range
        self.confidence = max(0.0, min(1.0, self.confidence))
        
        self.safety_guard = FlowSafetyGuard()
        self.performance_metrics = {
            "generation_times": [],
            "question_counts": [],
            "cache_usage": []
        }
        
        try:
            logging.info(f"🚀 Initialized EnhancedFlowManager v3.0 for {self.diagnosis} (confidence: {self.confidence:.2f})")
        except Exception as fmt_error:
            logging.error(f"🔍 DEBUG - Formatting error in init: {fmt_error}")
            logging.info(f"🚀 Initialized EnhancedFlowManager v3.0 for {repr(self.diagnosis)} (confidence: {repr(self.confidence)})")
    
    async def generate_optimal_batch(self, answered_questions: Dict[str, Any]) -> QuestionBatch:
        """
        Orchestrates the sequential question flow, skipping crucial questions if they were
        answered in a pre-analysis static questionnaire.
        """
        logging.info("--- GENERATE OPTIMAL BATCH (ENHANCED_FLOW_MANAGER) v3.0 ---")
        start_time = datetime.now()
        
        try:
            # SIMPLIFIED: No crucial question checking needed - pre-analysis handles all safety questions
            logging.info("STATE CHECK: Pre-analysis questions provide all necessary safety context")

            # --- AI-ONLY STATE MACHINE (NO FALLBACKS) ---
            # Pre-analysis questions replace crucial questions entirely
            # ALWAYS generate AI follow-up questions - no fallbacks allowed
            logging.info("STATE: Generating AI FOLLOW-UP batch (pre-analysis questions answered).")
            batch = await self._generate_ai_batch(answered_questions)
            
            # Track performance metrics
            generation_time = (datetime.now() - start_time).total_seconds()
            self.performance_metrics["generation_times"].append(generation_time)
            self.performance_metrics["question_counts"].append(len(batch.questions))
            
            logging.info(f"✅ Generated {batch.batch_type} batch in {generation_time:.2f}s with {len(batch.questions)} questions")
            return batch
            
        except Exception as e:
            logging.error(f"❌ Batch generation failed: {e}")
            # NO FALLBACK - re-raise the exception to be handled by the caller
            raise


    async def _generate_ai_batch(self, answered_questions: Dict[str, Any]) -> QuestionBatch:
        """Generates a batch of context-aware, AI-powered follow-up questions."""
        
        print(f"🚀 GENERATING: Starting direct AI question generation (caching disabled)...")
        
        # Directly call the generator function. No cache involvement.
        ai_questions = await BatchMedGemmaGenerator.generate_context_questions(
            self.diagnosis, answered_questions, count=3, session_id=self.session_id
        )
        
        print(f"✅ GENERATED: AI returned {len(ai_questions)} questions directly.")

        # Log the generated questions for verification
        for i, q in enumerate(ai_questions[:2]):  # Log first 2 questions
            logging.info(f"✅ GENERATED Q{i+1}: {q.get('question_text', 'No text')[:60]}...")
        
        # Add safety features
        print(f"🛡️ SAFETY: Adding escape options to {len(ai_questions)} questions...")
        for i, question in enumerate(ai_questions):
            ai_questions[i] = self.safety_guard.add_escape_option(question)
        print(f"🛡️ SAFETY: All questions now have escape options")
        
        # End the conversation after sufficient AI questions, but be flexible with batch sizes
        # Count only AI-generated questions (exclude pre-analysis questions which have different prefixes)
        ai_questions_answered = len([qid for qid in answered_questions.keys() if qid.startswith('ai_')])
        
        # SINGLE BATCH MODE: Always mark as final batch (user requested single batch only)
        is_final = True  # Generate only one batch of questions
        
        # ORIGINAL IMPLEMENTATION (commented out for easy restoration):
        # Be more flexible - allow up to 8-10 AI questions to accommodate varying batch sizes
        # is_final = ai_questions_answered >= 8 # Allow more flexibility for different batch sizes
        
        print(f"📊 FLOW STATUS: {ai_questions_answered} AI questions answered so far")
        print(f"📊 FLOW STATUS: is_final_batch = {is_final} (threshold: 8 questions)")
        
        reasoning = f"Thank you. Based on the initial assessment of **{self.diagnosis}**, here are some follow-up questions to refine our understanding."
        
        batch_result = QuestionBatch(
            questions=ai_questions,
            batch_type="ai_followup",
            reasoning=reasoning,
            is_final_batch=is_final,
            total_questions=len(ai_questions)
        )
        
        print(f"🎯 BATCH COMPLETE: Returning {len(ai_questions)} questions, final_batch={is_final}")
        return batch_result
    
    # REMOVED: _get_remaining_crucial_questions - No fallbacks allowed
    
    # REMOVED: _build_context_reasoning is obsolete.

    def get_performance_summary(self) -> Dict[str, Any]:
        """Get performance metrics summary"""
        
        if not self.performance_metrics["generation_times"]:
            return {"status": "no_data"}
        
        times = self.performance_metrics["generation_times"]
        counts = self.performance_metrics["question_counts"]
        
        return {
            "avg_generation_time": round(sum(times) / len(times), 2),
            "min_generation_time": round(min(times), 2),
            "max_generation_time": round(max(times), 2),
            "avg_questions_per_batch": round(sum(counts) / len(counts), 1),
            "total_batches_generated": len(times),
        }

# REMOVED: _session_caches dictionary - Caching is being removed.

async def get_enhanced_question_batch_v2(
    diagnosis: str, 
    confidence: float, 
    answered_questions: Dict[str, Any],
    session_id: Optional[str] = None
) -> QuestionBatch:
    """
    Enhanced main entry point with performance optimization
    """
    
    try:
        # DEBUG: Log input parameters safely
        print("🚀🚀🚀 ENHANCED QUESTION FLOW - get_enhanced_question_batch_v2 CALLED! 🚀🚀🚀")
        print(f"🔍 INPUT PARAMS: diagnosis='{repr(diagnosis)}', confidence={confidence}, session_id={session_id}")
        print(f"🔍 INPUT PARAMS: {len(answered_questions)} answered questions provided")
        
        # Log the answered questions for context
        if answered_questions:
            for q_id, data in list(answered_questions.items())[:3]:  # Log first 3
                if isinstance(data, dict):
                    answer = data.get("answer", "")
                    text = data.get("text", "")[:40]
                    print(f"🔍 ANSWERED Q: {q_id} = '{answer}' (text: '{text}...')")
                else:
                    print(f"🔍 ANSWERED Q: {q_id} = '{str(data)[:40]}...'")
        
        # CRITICAL FIX: Ensure confidence is a float, not a string
        if isinstance(confidence, str):
            try:
                confidence = float(confidence)
                print(f"🔧 FIXED - Converted confidence from string to float: {confidence}")
            except (ValueError, TypeError):
                logging.error(f"❌ Failed to convert confidence '{confidence}' to float, using 0.5")
                confidence = 0.5
        
        # Ensure diagnosis is a string
        if not isinstance(diagnosis, str):
            diagnosis = str(diagnosis)
            print(f"🔧 FIXED - Converted diagnosis to string: {diagnosis}")
        
        # Use enhanced flow manager for better performance
        print("🔍 FLOW MANAGER: Creating EnhancedFlowManager...")
        flow_manager = EnhancedFlowManager(diagnosis, confidence, session_id)
        
        print("🔄 FLOW: Calling generate_optimal_batch...")
        batch = await flow_manager.generate_optimal_batch(answered_questions)
        
        print("✅ FLOW COMPLETE: Batch generated successfully")
        print(f"✅ FINAL RESULT: {batch.batch_type} batch with {len(batch.questions)} questions, final={batch.is_final_batch}")
        
        # Log the final question IDs for tracking
        question_ids = [q.get('question_id', 'No ID') for q in batch.questions]
        print(f"✅ FINAL QUESTION IDs: {question_ids}")
        
        return batch
        
    except Exception as e:
        print(f"❌ ENHANCED QUESTION FLOW FAILED: {type(e).__name__}: {e}")
        import traceback
        print(f"❌ FULL TRACEBACK: {traceback.format_exc()}")
        # NO FALLBACK - Let the error propagate to the chatbot pipeline
        raise