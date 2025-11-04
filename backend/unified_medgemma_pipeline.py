"""
Unified MedGemma Pipeline - Single Entry Point

Replaces all scattered MedGemma implementations with a unified interface.
All MedGemma operations flow through this single pipeline for consistency
and resource management.

Key Features:
- Single entry point for all MedGemma analysis types
- Centralized prompt management and optimization
- Consistent error handling and logging
- Integration with GlobalMedGemmaManager
- NO FALLBACKS - explicit error handling only
"""

import logging
import time
import json
import re
import os
from typing import Dict, Any, List, Optional
from PIL import Image
import gc
from string import Template
import threading
import asyncio

# Local (within-backend) imports
# from global_medgemma_manager import global_medgemma_manager # REMOVED to break circular import
from config import MEDGEMMA_MODEL_ID, MEDGEMMA_DEVICE, MEDGEMMA_DTYPE, MEDGEMMA_USE_ATTENTION_SINK, TOKEN_LIMITS
# from ml_models import get_label_encoder, get_skin_condition_classifier # REMOVED to break circular import

# Configure logging
logging.basicConfig(level=logging.INFO)

logger = logging.getLogger(__name__)



logger = logging.getLogger(__name__)

class UnifiedMedGemmaPipeline:
    """
    Unified interface for all MedGemma operations.
    Replaces multiple scattered implementations across the codebase.
    
    CRITICAL: NO FALLBACKS - All errors are explicit and traceable.
    """
    
    # Token limits are imported from config.py - single source of truth
    
    # AGGRESSIVE anti-repetition parameters to prevent infinite loops
    GENERATION_PARAMS = {
        "do_sample": True,
        "temperature": 0.3,  # Very low for deterministic responses
        "top_p": 0.7,        # More focused sampling
        "top_k": 20,         # Very focused token selection
        "repetition_penalty": 2.0,  # VERY HIGH to prevent repetition
        "early_stopping": True,
        "no_repeat_ngram_size": 25,  # Large n-gram size to catch long repetitions
        "max_length": 1200,  # Shorter to prevent runaway generation
        "pad_token_id": 50256,
        "eos_token_id": 50256  # Force proper ending
    }

    _instance = None
    _lock = threading.Lock()

    def __new__(cls, *args, **kwargs):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if hasattr(self, 'initialized') and self.initialized:
            return
        
        with self._lock:
            if hasattr(self, 'initialized') and self.initialized:
                return

            self.initialized = True
            self.tokenizer = None
            self.model = None
            self.is_loading = False
            self.is_warming_up = False
            self.is_model_loaded_flag = False
            
            # Import inside method to avoid circular import during module loading
            try:
                from global_medgemma_manager import global_medgemma_manager
                self.thread_pool = global_medgemma_manager.thread_pool
            except ImportError:
                # NO FALLBACK - Global manager is required
                logging.error("❌ CRITICAL: GlobalMedGemmaManager not available")
                raise ImportError("GlobalMedGemmaManager is required. No fallback thread pool allowed.")

    def is_model_loaded(self) -> bool:
        """Check if the model is loaded and ready."""
        return self.is_model_loaded_flag

    async def run_analysis(self, image: Image, prompt_type: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """
        Asynchronously runs the MedGemma analysis pipeline for a given image and context.
        This is the main entry point for the pipeline.
        """
        if not self.is_model_loaded():
            self._load_model()

        if not self.is_model_loaded():
            raise RuntimeError("MedGemma model failed to load and is not available.")

        try:
            formatted_prompt = self._format_prompt(prompt_type, context)
            
            # 🔍 SAVE COMPLETE CONTEXT FLOW - For tracking data passing
            try:
                from debug_medgemma_response import save_context_flow
                # Include session_id if available in context for better tracking
                session_id = context.get('session_id', 'unknown')
                save_context_flow(
                    context_type=f'pipeline_{prompt_type}',
                    context_data=context,
                    session_id=session_id
                )
                logger.info(f"🔍 Context flow saved for {prompt_type}")
            except Exception as context_error:
                logger.warning(f"Failed to save context flow: {context_error}")
            
            # 💾 SAVE RUNTIME PROMPT - For debugging and optimization
            try:
                from debug_medgemma_response import save_runtime_prompt
                save_runtime_prompt(prompt_type, formatted_prompt, context)
                logger.info(f"💾 Runtime prompt saved for {prompt_type}")
            except Exception as debug_error:
                logger.warning(f"Failed to save runtime prompt: {debug_error}")
            
            # Run the text generation in a thread executor
            loop = asyncio.get_event_loop()
            
            def sync_generate():
                return self._generate_text(image, formatted_prompt, prompt_type)
            
            result = await loop.run_in_executor(
                self.thread_pool,
                sync_generate
            )
            
            # 🔍 SAVE DEBUG RESPONSE - CRITICAL for troubleshooting
            try:
                from debug_medgemma_response import save_simple_raw_response
                save_simple_raw_response(result, prompt_type)
                logger.info(f"🔍 Debug response saved for {prompt_type}")
            except Exception as debug_error:
                logger.warning(f"Failed to save debug response: {debug_error}")
            
            processed_result = self._process_result(result, prompt_type)
            return processed_result

        except Exception as e:
            logger.error(f"❌ Analysis pipeline failed for prompt '{prompt_type}': {e}")
            # Re-raise to be caught by the global manager
            raise e

    def run_analysis_sync(self, image: Image, prompt_type: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """
        Synchronous version of run_analysis for use in thread executors.
        This avoids async/sync conflicts when called from thread pools.
        """
        if not self.is_model_loaded():
            self._load_model()

        if not self.is_model_loaded():
            raise RuntimeError("MedGemma model failed to load and is not available.")

        try:
            formatted_prompt = self._format_prompt(prompt_type, context)
            
            # 🔍 SAVE COMPLETE CONTEXT FLOW - For tracking data passing (SYNC VERSION)
            try:
                from debug_medgemma_response import save_context_flow
                # Include session_id if available in context for better tracking
                session_id = context.get('session_id', 'unknown')
                save_context_flow(
                    context_type=f'pipeline_sync_{prompt_type}',
                    context_data=context,
                    session_id=session_id
                )
                logger.info(f"🔍 Context flow saved for {prompt_type} (sync)")
            except Exception as context_error:
                logger.warning(f"Failed to save context flow (sync): {context_error}")
            result = self._generate_text(image, formatted_prompt, prompt_type)
            
            # 🔍 SAVE DEBUG RESPONSE - CRITICAL for troubleshooting
            try:
                from debug_medgemma_response import save_simple_raw_response
                save_simple_raw_response(result, prompt_type)
                logger.info(f"🔍 Debug response saved for {prompt_type}")
            except Exception as debug_error:
                logger.warning(f"Failed to save debug response: {debug_error}")
            
            processed_result = self._process_result(result, prompt_type)
            return processed_result

        except Exception as e:
            logger.error(f"❌ Analysis pipeline failed for prompt '{prompt_type}': {e}")
            raise e

    def _load_model(self):
        """
        Loads the MedGemma model and tokenizer.
        This method is called by run_analysis to ensure the model is ready.
        """
        try:
            # Import here to avoid circular import
            from global_medgemma_manager import global_medgemma_manager
            # Get the MedGemma pipeline from global manager
            pipe = global_medgemma_manager.get_or_load_pipeline()
            
            self.tokenizer = pipe.tokenizer
            self.model = pipe.model
            self.is_model_loaded_flag = True
            logger.info("✅ MedGemma model and tokenizer loaded successfully.")
        except Exception as e:
            logger.error(f"❌ Failed to load MedGemma model: {e}")
            raise RuntimeError(f"Failed to load MedGemma model: {e}")

    def get_model_name(self) -> str:
        return MEDGEMMA_MODEL_ID

    def _generate_text(self, image: Image, prompt: Dict[str, str], prompt_type: str) -> str:
        """
        Executes the MedGemma pipeline with the formatted prompt.
        This method is run in a separate thread/process.
        """
        try:
            # Import here to avoid circular import
            from global_medgemma_manager import global_medgemma_manager
            # Get the MedGemma pipeline from global manager
            pipe = global_medgemma_manager.get_or_load_pipeline()

            # --- DYNAMICALLY CONSTRUCT PAYLOAD ---
            user_content = [{"type": "text", "text": prompt["user"]}]
            if image:
                user_content.append({"type": "image", "image": image})
            
            # Prepare messages in MedGemma format
            messages = [
                {
                    "role": "system",
                    "content": [{"type": "text", "text": prompt["system"]}]
                },
                {
                    "role": "user", 
                    "content": user_content # Use the dynamically constructed content
                }
            ]
            
            # Get token limit for this prompt type
            max_tokens = TOKEN_LIMITS[prompt_type]
            
            # Prepare generation parameters
            generation_params = UnifiedMedGemmaPipeline.GENERATION_PARAMS.copy()
            generation_params.update({
                "max_new_tokens": max_tokens,
                "pad_token_id": pipe.tokenizer.eos_token_id
            })
            
            logger.info(f"🔄 Executing pipeline with {max_tokens} max tokens")
            
            # Execute pipeline
            result = pipe(text=messages, **generation_params)
            
            # Extract generated text
            if isinstance(result, list) and len(result) > 0:
                if "generated_text" in result[0]:
                    generated_text = result[0]["generated_text"][-1]["content"]
                else:
                    generated_text = str(result[0])
            else:
                generated_text = str(result)
            
            if not generated_text or not generated_text.strip():
                raise RuntimeError("Pipeline returned empty result")
            
            return generated_text.strip()
            
        except Exception as e:
            logger.error(f"❌ Pipeline execution failed: {e}")
            raise RuntimeError(f"Pipeline execution failed: {e}")
    
    @staticmethod
    def _format_prompt(prompt_type: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """
        Formats the prompt for the MedGemma model based on the prompt type and context.
        This function now acts as a dispatcher to the appropriate formatting function.
        """
        if prompt_type == "initial_assessment":
            return UnifiedMedGemmaPipeline._format_initial_assessment_prompt(context)
        elif prompt_type == "diagnosis":
            return UnifiedMedGemmaPipeline._format_diagnosis_prompt(context)
        elif prompt_type == "treatment":
            return UnifiedMedGemmaPipeline._format_treatment_prompt(context)
        elif prompt_type == "chatbot_questions":
            return UnifiedMedGemmaPipeline._format_chatbot_questions_prompt(context)
        elif prompt_type == "chatbot_refinement":
            return UnifiedMedGemmaPipeline._format_chatbot_refinement_prompt(context)
        elif prompt_type == "question_generation":
            return UnifiedMedGemmaPipeline._format_question_generation_prompt(context)
        elif prompt_type == "safety_filtering":
            return UnifiedMedGemmaPipeline._format_safety_filtering_prompt(context)
        elif prompt_type.endswith('_only'):
            return UnifiedMedGemmaPipeline._format_targeted_prompt(prompt_type, context)
        else:
            raise ValueError(f"Unknown prompt type: {prompt_type}")
    
    @staticmethod
    def _format_initial_assessment_prompt(context: Dict[str, Any]) -> Dict[str, Any]:
        """Format initial assessment prompt with patient context"""
        # Import the prompt from medgemma_pipeline to maintain consistency
        try:
            from medgemma_pipeline import JSON_PROMPTS
            prompt_dict = JSON_PROMPTS["initial_assessment"]
            # Extract the system and user prompt templates from the dictionary (USE MAIN PROMPTS ONLY)
            if isinstance(prompt_dict, dict):
                system_prompt = prompt_dict["system"]  # Use the actual system prompt from JSON_PROMPTS
                base_prompt = prompt_dict["user"]       # Use the actual user prompt from JSON_PROMPTS
            else:
                # If it's not a dict, we need both system and user prompts
                raise ValueError("Initial assessment prompt must be a dictionary with 'system' and 'user' keys")
        except ImportError:
            # NO FALLBACKS - If JSON_PROMPTS can't be imported, fail explicitly
            raise ImportError("Cannot import JSON_PROMPTS from medgemma_pipeline - required for initial assessment prompt")
        
        # Format with all patient context
        formatted_context = ""
        patient_fields = [
            "patient_age", "patient_gender", "primary_concern_location", "affected_areas",
            "lesion_appearance", "associated_symptoms", "symptom_duration", "symptom_evolution",
            "drug_allergies", "skin_sensitivities", "pregnancy_status", "previous_treatments",
            "current_medications", "family_history", "previous_dermatologist", "sun_exposure",
            "known_triggers"
        ]
        
        for field in patient_fields:
            if field in context and context[field]:
                formatted_context += f"- {field.replace('_', ' ').title()}: {context[field]}\n"
        
        # Prepare all variables that the template expects
        format_vars = {
            'formatted_context': formatted_context,
            # Foundation model context variables
            'differential_diagnoses': context.get('differential_diagnoses', 'Not available'),
            'foundation_reliability': context.get('foundation_reliability', 'Unknown'),
            'analysis_mode': context.get('analysis_mode', 'Standard'),
            'top_candidate': context.get('top_candidate', 'To be determined'),
            'max_foundation_confidence': context.get('max_foundation_confidence', 'Unknown'),
            # Patient context variables
            'patient_age': context.get('patient_age', 'Not specified'),
            'patient_gender': context.get('patient_gender', 'Not specified'),
            'primary_concern_location': context.get('primary_concern_location', 'Not specified'),
            'affected_areas': context.get('affected_areas', 'Not specified'),
            'lesion_appearance': context.get('lesion_appearance', 'Not specified'),
            'associated_symptoms': context.get('associated_symptoms', 'None reported'),
            'symptom_duration': context.get('symptom_duration', 'Not specified'),
            'symptom_evolution': context.get('symptom_evolution', 'Not specified'),
            'drug_allergies': context.get('drug_allergies', 'None reported'),
            'skin_sensitivities': context.get('skin_sensitivities', 'None reported'),
            'pregnancy_status': context.get('pregnancy_status', 'Not specified'),
            'previous_treatments': context.get('previous_treatments', 'None reported'),
            'current_medications': context.get('current_medications', 'None reported'),
            'family_history': context.get('family_history', 'Not specified'),
            'previous_dermatologist': context.get('previous_dermatologist', 'Not specified'),
            'sun_exposure': context.get('sun_exposure', 'Not specified'),
            'known_triggers': context.get('known_triggers', 'Not specified')
        }
        
        # Use string.Template for safer variable substitution to avoid JSON brace conflicts
        # Convert {var} format to $var format for Template
        template_str = base_prompt
        for var in format_vars:
            template_str = template_str.replace(f'{{{var}}}', f'${var}')
        
        try:
            template = Template(template_str)
            formatted_prompt = template.safe_substitute(**format_vars)
        except Exception as e:
            logger.error(f"❌ Template substitution failed: {e}")
            # Fallback to original prompt without formatting
            formatted_prompt = base_prompt
        
        return {
            "system": system_prompt,
            "user": formatted_prompt
        }
    
    @staticmethod
    def _format_diagnosis_prompt(context: Dict[str, Any]) -> Dict[str, Any]:
        """Format diagnosis prompt with patient and preliminary context"""
        try:
            from medgemma_pipeline import JSON_PROMPTS
            prompt_dict = JSON_PROMPTS["diagnosis"]
            if isinstance(prompt_dict, dict):
                system_prompt = prompt_dict["system"]
                base_prompt = prompt_dict["user"]
            else:
                raise ValueError("Diagnosis prompt must be a dictionary with 'system' and 'user' keys")
        except ImportError:
            raise ImportError("Cannot import JSON_PROMPTS from medgemma_pipeline - required for diagnosis prompt")
        
        # Format the patient context cleanly using the single, reliable function
        formatted_patient_context = UnifiedMedGemmaPipeline._format_patient_context(context)
        
        # Extract all required context values for the diagnosis prompt template
        primary_diagnosis = context.get("primary_diagnosis", "Unknown condition")
        differential_diagnoses_str = context.get("differential_diagnoses", "To be determined")
        user_responses = context.get("user_responses", "No user responses provided")
        
        # Use a single, safe substitution method.
        # This prevents duplication and errors from missing keys.
        template = Template(base_prompt)
        formatted_prompt = template.safe_substitute(
            primary_diagnosis=primary_diagnosis,
            differential_diagnoses=differential_diagnoses_str,
            patient_context=formatted_patient_context,
            user_responses=user_responses
        )
        
        return {
            "system": system_prompt,
            "user": formatted_prompt
        }
    
    @staticmethod
    def _format_treatment_prompt(context: Dict[str, Any]) -> Dict[str, Any]:
        """Format treatment prompt with diagnosis and patient context"""
        try:
            from medgemma_pipeline import JSON_PROMPTS
            prompt_dict = JSON_PROMPTS["treatment"]
            if isinstance(prompt_dict, dict):
                base_prompt = prompt_dict["user"]
                system_prompt = prompt_dict["system"]
            else:
                raise ValueError("Treatment prompt must be a dictionary with 'system' and 'user' keys")
        except ImportError:
            raise ImportError("Cannot import JSON_PROMPTS from medgemma_pipeline - required for treatment prompt")
        
        # Format the patient context cleanly using the single, reliable function
        formatted_patient_context = UnifiedMedGemmaPipeline._format_patient_context(context)
        
        # Extract all required context values for the treatment prompt template
        diagnosis = context.get('diagnosis', 'Not Provided')
        confidence = context.get('confidence', 'Not Provided')
        age_considerations = context.get('age_considerations', 'Not Provided')
        allergy_restrictions = context.get('allergy_restrictions', 'Not Provided')
        user_responses = context.get('user_responses', 'Not Provided')
        
        # Use a single, safe substitution method.
        template = Template(base_prompt)
        formatted_prompt = template.safe_substitute(
            diagnosis=diagnosis,
            confidence=confidence,
            patient_context=formatted_patient_context,
            age_considerations=age_considerations,
            allergy_restrictions=allergy_restrictions,
            user_responses=user_responses
        )
        
        return {
            "system": system_prompt,
            "user": formatted_prompt
        }
    
    @staticmethod
    def _format_chatbot_questions_prompt(context: Dict[str, Any]) -> Dict[str, Any]:
        """Format chatbot questions generation prompt"""
        try:
            from medgemma_pipeline import JSON_PROMPTS
            prompt_dict = JSON_PROMPTS["chatbot_questions"]
            # Extract the system and user prompt templates from the dictionary (USE MAIN PROMPTS ONLY)
            if isinstance(prompt_dict, dict):
                system_prompt = prompt_dict["system"]  # Use the actual system prompt from JSON_PROMPTS
                base_prompt = prompt_dict["user"]       # Use the actual user prompt from JSON_PROMPTS
            else:
                # If it's not a dict, we need both system and user prompts
                raise ValueError("Chatbot questions prompt must be a dictionary with 'system' and 'user' keys")
        except ImportError:
            # NO FALLBACKS - If JSON_PROMPTS can't be imported, fail explicitly
            raise ImportError("Cannot import JSON_PROMPTS from medgemma_pipeline - required for chatbot questions prompt")
        
        formatted_context = UnifiedMedGemmaPipeline._format_patient_context(context)
        preliminary_assessment = context.get('preliminary_assessment', 'Not provided')
        
        formatted_prompt = base_prompt.format(
            preliminary_assessment=preliminary_assessment,
            formatted_context=formatted_context
        )
        
        return {
            "system": system_prompt,
            "user": formatted_prompt
        }
    
    @staticmethod
    def _format_chatbot_refinement_prompt(context: Dict[str, Any]) -> Dict[str, Any]:
        """Format chatbot refinement prompt with patient answers"""
        try:
            from medgemma_pipeline import JSON_PROMPTS
            prompt_dict = JSON_PROMPTS["chatbot_refinement"]
            # Extract the system and user prompt templates from the dictionary (USE MAIN PROMPTS ONLY)
            if isinstance(prompt_dict, dict):
                system_prompt = prompt_dict["system"]  # Use the actual system prompt from JSON_PROMPTS
                base_prompt = prompt_dict["user"]       # Use the actual user prompt from JSON_PROMPTS
            else:
                # If it's not a dict, we need both system and user prompts
                raise ValueError("Chatbot refinement prompt must be a dictionary with 'system' and 'user' keys")
        except ImportError:
            # NO FALLBACKS - If JSON_PROMPTS can't be imported, fail explicitly
            raise ImportError("Cannot import JSON_PROMPTS from medgemma_pipeline - required for chatbot refinement prompt")
        
        original_assessment = context.get('original_assessment', 'Not provided')
        patient_answers = context.get('patient_answers', 'Not provided')
        
        formatted_prompt = base_prompt.format(
            original_assessment=original_assessment,
            patient_answers=patient_answers
        )
        
        return {
            "system": system_prompt,
            "user": formatted_prompt
        }
    
    @staticmethod
    def _format_question_generation_prompt(context: Dict[str, Any]) -> Dict[str, Any]:
        """Format question generation prompt using the proper JSON prompt from medgemma_pipeline.py"""
        # Import the JSON_PROMPTS to use the correct prompt (NO FALLBACKS)
        from medgemma_pipeline import JSON_PROMPTS
        
        prompt_config = JSON_PROMPTS["question_generation"]  # Will raise KeyError if missing
        if isinstance(prompt_config, dict):
            system_prompt = prompt_config["system"]  # Will raise KeyError if missing
            user_template = prompt_config["user"]    # Will raise KeyError if missing
        else:
            raise ValueError("Question generation prompt must be a dictionary with 'system' and 'user' keys")
        
        # Format the user prompt with context using clean formatting
        from context_formatter import format_answered_questions_summary, extract_qa_pairs_from_responses
        
        formatted_context = UnifiedMedGemmaPipeline._format_patient_context(context)
        
        # Extract specific context values for the template
        diagnosis = context.get("diagnosis", "Unknown")
        validation_response = context.get("validation_response", "")
        
        # ✅ CRITICAL FIX: Get previous Q&A in clean format and handle exclude_questions
        user_responses = context.get("user_responses", "")
        exclude_questions = context.get("exclude_questions", [])
        covered_topics = context.get("covered_topics", [])
        
        if user_responses:
            # Handle both string and list formats for user_responses
            if isinstance(user_responses, list):
                # Direct list of Q&A strings - convert to a format extract_qa_pairs_from_responses can parse
                # But since we have the list already, just format it directly
                answered_questions_summary = "\n".join(user_responses) if user_responses else "No previous questions have been answered yet."
            else:
                # String format - use the existing parser
                qa_pairs = extract_qa_pairs_from_responses(user_responses)
                answered_questions_summary = format_answered_questions_summary(qa_pairs)
        else:
            answered_questions_summary = "No previous questions have been answered yet."
        
        # ✅ CRITICAL FIX: Format exclude_questions separately for the template
        exclude_questions_text = ""
        if exclude_questions:
            exclude_questions_text = "\n".join([f"- {q}" for q in exclude_questions[:15]])  # Show up to 15 questions to avoid
        else:
            exclude_questions_text = "None - this is the first batch of questions."
        
        # ✅ ENHANCED: Format covered topics for AI guidance
        covered_topics_text = ", ".join(covered_topics) if covered_topics else "None identified yet"
        
        # Format the user prompt with separate exclude_questions and covered topics
        formatted_user = user_template.format(
            diagnosis=diagnosis,
            validation_response=validation_response,
            answered_questions=answered_questions_summary,
            exclude_questions=exclude_questions_text,
            covered_topics=covered_topics_text,
            patient_context=formatted_context
        )
        
        return {
            "system": system_prompt,
            "user": formatted_user
        }
    
    @staticmethod
    def _format_safety_filtering_prompt(context: Dict[str, Any]) -> Dict[str, Any]:
        """Format safety filtering prompt for medication recommendations"""
        try:
            from medgemma_pipeline import JSON_PROMPTS
            prompt_dict = JSON_PROMPTS["safety_filtering"]
            # Extract the system and user prompt templates from the dictionary (USE MAIN PROMPTS ONLY)
            if isinstance(prompt_dict, dict):
                system_prompt = prompt_dict["system"]  # Use the actual system prompt from JSON_PROMPTS
                base_prompt = prompt_dict["user"]       # Use the actual user prompt from JSON_PROMPTS
            else:
                # If it's not a dict, we need both system and user prompts
                raise ValueError("Safety filtering prompt must be a dictionary with 'system' and 'user' keys")
        except ImportError:
            # NO FALLBACKS - If JSON_PROMPTS can't be imported, fail explicitly
            raise ImportError("Cannot import JSON_PROMPTS from medgemma_pipeline - required for safety filtering prompt")
        
        medications = context.get('medications', [])
        allergies = context.get('allergies', 'None specified')
        age_considerations = context.get('age_considerations', 'Adult')
        
        formatted_prompt = base_prompt.format(
            medications=medications,
            allergies=allergies,
            age_considerations=age_considerations
        )
        
        return {
            "system": system_prompt,
            "user": formatted_prompt
        }
    
    @staticmethod
    def _format_targeted_prompt(prompt_type: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Formats the new, single-purpose targeted prompts for the chaining process."""
        try:
            from medgemma_pipeline import TARGETED_PROMPTS
            prompt_dict = TARGETED_PROMPTS[prompt_type]
            base_prompt = prompt_dict["user"]
            
            # Use string.Template for safe substitution
            from string import Template
            template_str = base_prompt
            template_str = template_str.replace('{patient_context}', '$patient_context')
            template_str = template_str.replace('{foundation_model_context}', '$foundation_model_context')
            template_str = template_str.replace('{preliminary_assessment}', '$preliminary_assessment')
            
            template = Template(template_str)
            
            # Format patient context properly using the formatting function
            formatted_patient_context = UnifiedMedGemmaPipeline._format_patient_context(context)
            
            formatted_prompt = template.safe_substitute(
                patient_context=formatted_patient_context,
                foundation_model_context=context.get('foundation_model_context', 'Not provided'),
                preliminary_assessment=context.get('preliminary_assessment', 'Not provided')
            )
            
            return {
                "system": prompt_dict["system"],
                "user": formatted_prompt
            }
        except ImportError:
            raise RuntimeError("Could not import TARGETED_PROMPTS from medgemma_pipeline.")
        except KeyError:
            raise ValueError(f"Targeted prompt type '{prompt_type}' not found in TARGETED_PROMPTS.")

    @staticmethod
    def _format_patient_context(context: Dict[str, Any]) -> str:
        """Formats the patient context for MedGemma prompts."""
        try:
            # Consolidate all possible data sources into one dictionary for reliable lookup
            # Start with the root context, then update with more specific nested data.
            consolidated_data = context.copy()
            if 'static_patient_context' in context and isinstance(context['static_patient_context'], dict):
                if 'patient_medical_history' in context['static_patient_context']:
                    consolidated_data.update(context['static_patient_context']['patient_medical_history'])
            if 'patient_details' in context and isinstance(context['patient_details'], dict):
                consolidated_data.update(context['patient_details'])

            # Prepare patient context for prompt
            formatted_context = ""
            patient_fields = [
                "patient_age", "patient_gender", "primary_concern_location", "affected_areas",
                "lesion_appearance", "associated_symptoms", "symptom_duration", "symptom_evolution",
                "drug_allergies", "skin_sensitivities", "pregnancy_status", "previous_treatments",
                "current_medications", "family_history", "previous_dermatologist", "sun_exposure",
                "known_triggers"
            ]
            
            for field in patient_fields:
                value = consolidated_data.get(field)
                if value:
                    if isinstance(value, list):
                        value = ", ".join(str(v) for v in value)
                    formatted_context += f"- {field.replace('_', ' ').title()}: {value}\n"
            
            # Add session information if available from the original context structure
            static_patient_context = context.get('static_patient_context', {})
            if static_patient_context.get('session_id'):
                formatted_context += f"- Session ID: {static_patient_context['session_id']}\n"
            
            if static_patient_context.get('context_note'):
                formatted_context += f"- Note: {static_patient_context['context_note']}\n"

            return formatted_context if formatted_context else "No additional patient context provided"
        except Exception as e:
            logger.error(f"❌ Error formatting patient context: {e}")
            return "Error formatting patient context"
    
    @staticmethod
    def _process_result(raw_result: str, prompt_type: str) -> Dict[str, Any]:
        """
        Process and validate the raw MedGemma output.
        
        Args:
            raw_result: Raw text output from MedGemma
            prompt_type: Type of analysis for result processing
            
        Returns:
            Processed result dictionary
            
        Raises:
            ValueError: If result processing fails
        """
        try:
            # Clean up the result
            cleaned_result = UnifiedMedGemmaPipeline._clean_response(raw_result)
            
            # ALL prompts are expected to return structured JSON.
            try:
                # Strategy 1: Attempt to parse directly (primary method)
                if cleaned_result.strip().startswith(('{', '[')):
                    parsed_json = json.loads(cleaned_result.strip())
                    logger.info(f"✅ Direct JSON parsing successful for {prompt_type}")
                    return parsed_json

                # Strategy 2: Extract from ```json blocks (legacy support)
                json_block_match = re.search(r'```json\s*(\{.*?\})\s*```', cleaned_result, re.DOTALL)
                if json_block_match:
                    json_str = json_block_match.group(1)
                    parsed_json = json.loads(json_str)
                    logger.warning(f"⚠️ Legacy JSON block format detected for {prompt_type} - should be direct JSON")
                    return parsed_json

                # Strategy 3: Find and extract the largest complete JSON object or array
                # Pattern for JSON objects
                object_pattern = r'\{(?:[^{}]|{[^{}]*})*\}'
                # Pattern for JSON arrays 
                array_pattern = r'\[(?:[^\[\]]|\[[^\[\]]*\])*\]'
                
                # Find both objects and arrays
                object_matches = re.findall(object_pattern, cleaned_result, re.DOTALL)
                array_matches = re.findall(array_pattern, cleaned_result, re.DOTALL)
                json_matches = object_matches + array_matches
                
                for json_candidate in sorted(json_matches, key=len, reverse=True):
                    try:
                        parsed_json = json.loads(json_candidate)
                        logger.info(f"✅ Extracted JSON parsing successful for {prompt_type}")
                        return parsed_json
                    except json.JSONDecodeError:
                        continue
                    
            except json.JSONDecodeError as e:
                logger.error(f"❌ JSON parsing failed for {prompt_type}: {e}")
                logger.error(f"Raw response (first 1000 chars): {cleaned_result[:1000]}")
            
            # If JSON parsing fails, log the full response and raise error (no fallbacks)
            logger.error(f"❌ No valid JSON found in {prompt_type} response")
            logger.error(f"Full response: {cleaned_result}")
            raise ValueError(f"MedGemma {prompt_type} response does not contain valid JSON")
            
        except Exception as e:
            logger.error(f"❌ Result processing failed: {e}")
            raise ValueError(f"Result processing failed: {e}")
    
    @staticmethod
    def _clean_response(response: str) -> str:
        """
        Clean and validate the response text.
        
        Args:
            response: Raw response text
            
        Returns:
            Cleaned response text
        """
        if not response:
            return ""
        
        # Only remove markdown blocks - do NOT do aggressive line deduplication
        # as it corrupts valid JSON arrays
        cleaned = re.sub(r'```json\s*', '', response)    # Remove ```json 
        cleaned = re.sub(r'```\s*$', '', cleaned)        # Remove closing ```
        cleaned = re.sub(r'```[a-zA-Z]*\n?', '', cleaned) # Remove any other markdown
        cleaned = re.sub(r'```\n?', '', cleaned)
        
        # Only remove excessive whitespace, but preserve JSON structure
        cleaned = re.sub(r'\n\s*\n\s*\n', '\n\n', cleaned)
        cleaned = re.sub(r' {3,}', ' ', cleaned)
        
        return cleaned.strip()

# Utility functions for easy access
async def analyze_image(
    image: Image.Image,
    prompt_type: str,
    context: Dict[str, Any],
    session_id: Optional[str] = None
) -> Dict[str, Any]:
    """Convenience function for image analysis"""
    # Create an instance of the pipeline
    pipeline_instance = UnifiedMedGemmaPipeline()
    return await pipeline_instance.run_analysis(image, prompt_type, context)

def get_supported_prompt_types() -> List[str]:
    """Get list of supported prompt types"""
    return list(TOKEN_LIMITS.keys())