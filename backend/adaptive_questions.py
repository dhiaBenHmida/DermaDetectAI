# Adaptive Medical Questions System
# Completely dynamic - no static conditions or hardcoded diagnostics
# Uses AI analysis to determine appropriate questions and options

from typing import Dict, List, Any, Optional, Union
import logging
import asyncio
from PIL import Image
import io
import torch

# --- UPDATED: Use Global Manager instead of local ThreadPoolExecutor ---
from global_medgemma_manager import global_medgemma_manager
from unified_medgemma_pipeline import UnifiedMedGemmaPipeline

# REMOVED: Local ThreadPoolExecutor - now managed globally  
# thread_pool_executor = ThreadPoolExecutor(max_workers=8)

# Base question templates that get dynamically filled
QUESTION_TEMPLATES = {
    "demographics": {
        "age_range": {
            "template": "What is your age range?",
            "base_options": ["Under 18", "18-25", "25-45", "Over 45"],
            "rationale_template": "Age is crucial for determining appropriate treatment approaches and safety considerations.",
            "importance": "high"
        }
    },
    
    "temporal": {
        "duration": {
            "template": "How long have you been experiencing these {condition_type} concerns?",
            "base_options": ["Less than 1 month", "1-3 months", "3-6 months", "6-12 months", "Over 1 year"],
            "rationale_template": "Duration helps differentiate between acute and chronic {condition_type} and guides treatment urgency.",
            "importance": "high"
        },
        
        "evolution": {
            "template": "How have your {condition_type} symptoms changed over time?",
            "base_options": ["Getting worse rapidly", "Getting worse gradually", "Staying about the same", "Getting better slowly", "Comes and goes"],
            "rationale_template": "Symptom evolution helps distinguish between progressive, stable, and episodic {condition_type}.",
            "importance": "high"
        }
    },
    
    "causative": {
        "triggers": {
            "template": "Have you noticed any triggers that make your {condition_name} worse?",
            "rationale_template": "Identifying triggers specific to {condition_name} helps confirm diagnosis and guide lifestyle recommendations.",
            "importance": "high",
            "requires_ai_options": True,
            "allow_multiple_selection": True
        }
    },
    
    "therapeutic": {
        "treatments": {
            "template": "What treatments have you tried for this condition?",
            "rationale_template": "Treatment history helps avoid ineffective approaches and guides treatment intensity.",
            "importance": "medium", 
            "requires_ai_options": True,
            "allow_multiple_selection": True
        }
    },
    
    "symptomatic": {
        "associated_symptoms": {
            "template": "Do you experience any additional symptoms with your {condition_name}?",
            "rationale_template": "Associated symptoms help confirm {condition_name} and differentiate from similar conditions.",
            "importance": "medium",
            "requires_ai_options": True,
            "allow_multiple_selection": True
        }
    },
    
    "hereditary": {
        "family_history": {
            "template": "Do you have a family history of {condition_name} or similar skin conditions?",
            "base_options": ["No family history", "Yes, immediate family", "Yes, extended family", "Unsure"],
            "rationale_template": "Genetic predisposition influences treatment approach and long-term management strategies.",
            "importance": "low"
        }
    },
    
    "safety": {
        "drug_allergies": {
            "template": "Do you have any known allergies to medications or topical treatments?",
            "base_options": ["No known allergies", "Antibiotics (penicillin, erythromycin, etc.)", "Topical steroids", "Retinoids (tretinoin, adapalene)", "Benzoyl peroxide", "Salicylic acid", "Sulfa drugs", "Other allergies"],
            "rationale_template": "Allergy information is critical for safe treatment recommendations and preventing adverse reactions.",
            "importance": "critical",
            "allow_multiple_selection": True,
            "mandatory": True,
            "allow_other_option": True
        },
        "contact_allergies": {
            "template": "Do you have any known skin sensitivities or contact allergies?",
            "base_options": ["No known sensitivities", "Fragrances", "Preservatives", "Metals (nickel, cobalt)", "Latex", "Cosmetic ingredients", "Essential oils", "Other sensitivities"],
            "rationale_template": "Contact allergies help guide safe skincare and cosmetic recommendations.",
            "importance": "high",
            "allow_multiple_selection": True,
            "allow_other_option": True
        }
    }
}

async def generate_ai_options(question_type: str, context: Dict[str, Any]) -> List[str]:
    """
    Use AI to generate dynamic, contextual options for a question.
    
    Args:
        question_type: Type of question (triggers, treatments, symptoms)
        context: Context including diagnosis, previous answers, etc.
        
    Returns:
        List of AI-generated options
    """
    
    try:
        # Check MedGemma availability - CRITICAL: No fallbacks allowed
        medgemma_available = False
        try:
            import medgemma_pipeline
            medgemma_available = medgemma_pipeline.medgemma_pipe is not None
        except Exception:
            medgemma_available = False
        
        if not medgemma_available:
            logging.error("MedGemma not available for option generation - cannot generate safe medical questions")
            return []  # Return empty list - no unsafe fallbacks
        
        # Defensive programming - ensure context is properly structured
        if not isinstance(context, dict):
            logging.error(f"Invalid context type: {type(context)}. Expected dict.")
            return []
            
        primary_diagnosis = context.get('primary_diagnosis', 'skin condition')
        answered_questions = context.get('answered_questions', {})
        
        # Ensure answered_questions is a dict
        if not isinstance(answered_questions, dict):
            logging.error(f"Invalid answered_questions type: {type(answered_questions)}. Expected dict.")
            answered_questions = {}
        
        # Create context summary with debugging
        context_summary = []
        logging.info(f"DEBUG: answered_questions type: {type(answered_questions)}")
        logging.info(f"DEBUG: answered_questions content: {answered_questions}")
        
        if answered_questions:
            try:
                for q_id, answer in answered_questions.items():
                    # Handle both single answers and multiple selections
                    if isinstance(answer, list):
                        answer_str = ", ".join(answer)
                        context_summary.append(f"{q_id}: {answer_str}")
                    else:
                        context_summary.append(f"{q_id}: {answer}")
            except Exception as debug_error:
                logging.error(f"DEBUG: Error iterating answered_questions: {debug_error}")
                logging.error(f"DEBUG: answered_questions structure: {repr(answered_questions)}")
                return []
        
        context_text = "\n".join(context_summary) if context_summary else "No previous answers"
        
        if question_type == "triggers":
            prompt = f"""Based on the diagnosis "{primary_diagnosis}" and this context:
{context_text}

Generate exactly ONE JSON array with 6-8 specific trigger options for this condition.

CRITICAL: Return ONLY ONE JSON array, nothing else. No explanations, no multiple arrays, no markdown formatting.

Example format: ["trigger1", "trigger2", "trigger3", "trigger4", "trigger5", "trigger6", "No obvious triggers"]

Your response must start with [ and end with ]"""

        elif question_type == "treatments":
            # Look for age information in answered questions
            age_context = ''
            try:
                for q_id, answer in answered_questions.items():
                    if 'age' in q_id.lower():
                        # Handle both single answers and multiple selections (though age should be single)
                        if isinstance(answer, list):
                            age_context = ", ".join(answer)
                        else:
                            age_context = answer
                        break
            except Exception as age_error:
                logging.error(f"DEBUG: Error accessing age from answered_questions: {age_error}")
                age_context = ''
            
            prompt = f"""Based on the diagnosis "{primary_diagnosis}", age group "{age_context}", and this context:
{context_text}

Generate exactly ONE JSON array with 5-7 treatment options for this condition and age group.

CRITICAL: Return ONLY ONE JSON array, nothing else. No explanations, no multiple arrays, no markdown formatting.

Example format: ["No treatments tried", "treatment1", "treatment2", "treatment3", "treatment4", "treatment5"]

Your response must start with [ and end with ]"""

        elif question_type == "associated_symptoms":
            prompt = f"""Based on the diagnosis "{primary_diagnosis}" and this context:
{context_text}

Generate exactly ONE JSON array with 5-7 associated symptoms for this condition.

CRITICAL: Return ONLY ONE JSON array, nothing else. No explanations, no multiple arrays, no markdown formatting.

Example format: ["symptom1", "symptom2", "symptom3", "symptom4", "symptom5", "No additional symptoms"]

Your response must start with [ and end with ]"""

        elif question_type == "progression_urgency":
            prompt = f"""Based on the diagnosis "{primary_diagnosis}" and this context:
{context_text}

Generate exactly ONE JSON array with 5-6 progression timeframe options for this condition.

CRITICAL: Return ONLY ONE JSON array, nothing else. No explanations, no multiple arrays, no markdown formatting.

Example format: ["Within hours", "Within days", "Over several days", "Gradual over weeks", "Slow progression over months"]

Your response must start with [ and end with ]"""

        elif question_type == "treatment_effectiveness":
            prompt = f"""Based on the diagnosis "{primary_diagnosis}" and this context:
{context_text}

Generate exactly ONE JSON array with 5-7 treatment effectiveness levels for this condition.

CRITICAL: Return ONLY ONE JSON array, nothing else. No explanations, no multiple arrays, no markdown formatting.

Example format: ["No improvement", "Slight improvement", "Moderate improvement", "Significant improvement", "Nearly complete relief"]

Your response must start with [ and end with ]"""

        else:
            logging.error(f"Unknown question type {question_type} - cannot generate safe options")
            return []
        
        # Generate options using MedGemma - but use text-only generation for question options
        def option_generator():
            import medgemma_pipeline
            
            # For generating question options, we don't need the image-text-to-text capability
            # We just need the text generation capability of the underlying model
            # Use the tokenizer and model directly for text-only generation
            
            # Get the underlying model and tokenizer from the pipeline
            model = medgemma_pipeline.medgemma_pipe.model
            tokenizer = medgemma_pipeline.medgemma_pipe.tokenizer
            
            # Encode the prompt with proper tokenization
            inputs = tokenizer(prompt, return_tensors="pt", padding=True, truncation=True)
            
            # Move inputs to the same device as the model
            device = next(model.parameters()).device
            inputs = {k: v.to(device) for k, v in inputs.items()}
            
            # Generate using the model directly
            with torch.no_grad():
                outputs = model.generate(
                    **inputs,
                    max_new_tokens=300,
                    do_sample=True,
                    temperature=0.7,
                    top_p=0.9,
                    pad_token_id=tokenizer.eos_token_id
                )
            
            # Decode the output
            input_length = inputs['input_ids'].shape[1]
            generated_text = tokenizer.decode(outputs[0][input_length:], skip_special_tokens=True)
            
            # Return in the expected format for compatibility with the rest of the code
            return [{"generated_text": [{"content": generated_text}]}]
        
        # UPDATED: Use the unified pipeline directly
        from unified_medgemma_pipeline import UnifiedMedGemmaPipeline
        pipeline_instance = UnifiedMedGemmaPipeline()
        
        # Since this is question generation, we need to create a proper prompt context
        context = {
            'question_type': question_type,
            'existing_questions': list(existing_questions.keys()),
            'rationales': [q.rationale for q in existing_questions.values()]
        }
        
        # Use a simple dummy image for question generation (this should be refactored to not require image)
        from PIL import Image
        import numpy as np
        dummy_image = Image.fromarray(np.zeros((224, 224, 3), dtype=np.uint8))
        
        output = await pipeline_instance.run_analysis(
            image=dummy_image,
            prompt_type="question_generation", 
            context=context
        )
        
        logging.info(f"DEBUG: MedGemma output type: {type(output)}")
        logging.info(f"DEBUG: MedGemma output structure: {output}")
        
        # Safely extract the generated text
        try:
            logging.info("DEBUG: Starting output extraction")
            
            if isinstance(output, list) and len(output) > 0:
                first_output = output[0]
                logging.info(f"DEBUG: First output type: {type(first_output)}")
                logging.info(f"DEBUG: First output keys: {first_output.keys() if isinstance(first_output, dict) else 'Not a dict'}")
                
                if "generated_text" in first_output:
                    generated_text_list = first_output["generated_text"]
                    logging.info(f"DEBUG: generated_text type: {type(generated_text_list)}")
                    logging.info(f"DEBUG: generated_text length: {len(generated_text_list) if hasattr(generated_text_list, '__len__') else 'No length'}")
                    
                    if isinstance(generated_text_list, list) and len(generated_text_list) > 0:
                        last_item = generated_text_list[-1]
                        logging.info(f"DEBUG: Last item type: {type(last_item)}")
                        logging.info(f"DEBUG: Last item structure: {last_item}")
                        
                        if isinstance(last_item, dict):
                            if "content" in last_item:
                                generated_text = last_item["content"]
                                logging.info(f"DEBUG: Successfully extracted content of type: {type(generated_text)}")
                            else:
                                logging.error(f"DEBUG: 'content' key not found in last_item. Available keys: {list(last_item.keys())}")
                                return []
                        else:
                            if isinstance(last_item, str):
                                generated_text = last_item
                                logging.info("DEBUG: Using last_item directly as it appears to be the generated text string")
                            else:
                                logging.error("DEBUG: Cannot handle this output format")
                                return []
                    else:
                        logging.error(f"DEBUG: generated_text is not a list or is empty: {generated_text_list}")
                        return []
                else:
                    logging.error(f"DEBUG: No 'generated_text' key in output: {first_output}")
                    return []
            else:
                logging.error(f"DEBUG: Output is not a list or is empty: {output}")
                return []
                
        except Exception as extract_error:
            logging.error(f"DEBUG: Error extracting generated text: {extract_error}")
            logging.error(f"DEBUG: Extract error type: {type(extract_error)}")
            logging.error(f"DEBUG: Output at error: {repr(output)}")
            import traceback
            logging.error(f"DEBUG: Full traceback: {traceback.format_exc()}")
            return []
        
        # Parse JSON response - FORCE extraction of first valid JSON array only
        import json
        import re
        try:
            # Find the FIRST JSON array and ignore everything else
            # Use regex to find the first complete JSON array
            json_pattern = r'\[\s*(?:"[^"]*"\s*,?\s*)*"[^"]*"\s*\]'
            match = re.search(json_pattern, generated_text)
            
            if match:
                json_text = match.group(0)
                options = json.loads(json_text)
                
                if isinstance(options, list) and len(options) > 0:
                    logging.info(f"Generated {len(options)} AI options for {question_type} (forced single array extraction)")
                    return options
            else:
                # Fallback: Try simpler extraction
                json_start = generated_text.find('[')
                if json_start != -1:
                    # Find the matching closing bracket for the FIRST array
                    bracket_count = 0
                    json_end = json_start
                    for i in range(json_start, len(generated_text)):
                        if generated_text[i] == '[':
                            bracket_count += 1
                        elif generated_text[i] == ']':
                            bracket_count -= 1
                            if bracket_count == 0:
                                json_end = i + 1
                                break
                    
                    if json_end > json_start:
                        json_text = generated_text[json_start:json_end]
                        options = json.loads(json_text)
                        
                        if isinstance(options, list) and len(options) > 0:
                            logging.info(f"Generated {len(options)} AI options for {question_type} (fallback extraction)")
                            return options
        
        except Exception as parse_error:
            logging.error(f"Error parsing AI-generated options: {parse_error}")
        
        # CRITICAL: No fallbacks - return empty list to prevent false diagnosis
        logging.error("AI option generation failed - cannot provide safe medical options")
        return []
        
    except Exception as e:
        logging.error(f"Error generating AI options: {e}")
        logging.error(f"Error type: {type(e)}")
        import traceback
        logging.error(f"Full traceback: {traceback.format_exc()}")
        logging.error("AI option generation failed - cannot provide safe medical options")
        return []

# REMOVED: get_fallback_options function eliminated to prevent false diagnoses
# No fallback mechanisms allowed - system must use AI-generated options only

async def get_adaptive_question(
    question_category: str,
    question_type: str,
    context: Dict[str, Any]
) -> Optional[Dict[str, Any]]:
    """
    Generate a completely adaptive question based on context.
    
    Args:
        question_category: Category (demographics, temporal, etc.)
        question_type: Specific question type
        context: Full context including diagnosis and answers
        
    Returns:
        Adaptive question dict or None
    """
    
    try:
        template_category = QUESTION_TEMPLATES.get(question_category, {})
        template = template_category.get(question_type)
        
        if not template:
            return None
        
        primary_diagnosis = context.get('primary_diagnosis', 'skin condition')
        answered_questions = context.get('answered_questions', {})
        
        # Use actual diagnosis as condition type for specific questions
        condition_type = primary_diagnosis.lower()  # Use actual diagnosis instead of generic "skin"
        condition_name = primary_diagnosis.lower()
        
        # Build question text
        question_text = template["template"].format(
            condition_type=condition_type,
            condition_name=condition_name
        )
        
        # Build rationale
        rationale = template["rationale_template"].format(
            condition_type=condition_type,
            condition_name=condition_name
        )
        
        # Get options - CRITICAL: Only use safe, validated options
        if template.get("requires_ai_options", False):
            options = await generate_ai_options(question_type, context)
            # If AI generation fails (returns empty list), skip this question entirely
            if not options:
                logging.error(f"AI option generation failed for {question_type} - question skipped for safety")
                return None
        else:
            options = template.get("base_options", [])
            # Ensure base options exist and are safe
            if not options:
                logging.error(f"No safe options available for {question_type} - question skipped")
                return None
        
        # Apply context-based modifications
        if question_type == "evolution":
            # Look for duration information in answered questions
            duration = ''
            for q_id, answer in answered_questions.items():
                if 'duration' in q_id.lower():
                    # Handle both single answers and multiple selections (though duration should be single)
                    if isinstance(answer, list):
                        duration = ", ".join(answer)
                    else:
                        duration = answer
                    break
            
            if duration and "Less than 1 month" in duration:
                # Filter out long-term options for recent onset
                options = [opt for opt in options if "Seasonal" not in opt and "years" not in opt.lower()]
        
        return {
            "question_id": f"{question_category}_{question_type}",
            "question_text": question_text,
            "options": options,
            "rationale": rationale,
            "medical_importance": template["importance"],
            "allow_multiple_selection": template.get("allow_multiple_selection", False),
            "mandatory": template.get("mandatory", False),
            "allow_other_option": template.get("allow_other_option", False)
        }
        
    except Exception as e:
        logging.error(f"Error generating adaptive question: {e}")
        return None

async def get_next_adaptive_question(
    primary_diagnosis: str,
    answered_questions: Dict[str, Union[str, List[str]]]
) -> Optional[Dict[str, Any]]:
    """
    Get the next adaptive question based on diagnosis and context.
    
    Args:
        primary_diagnosis: Primary diagnosis from MedGemma
        answered_questions: Previously answered questions
        
    Returns:
        Next adaptive question or None if complete
    """
    
    context = {
        "primary_diagnosis": primary_diagnosis,
        "answered_questions": answered_questions
    }
    
    # Dynamic question flow based on what's been answered
    # Note: Safety questions are mandatory and checked first
    question_flow = [
        ("demographics", "age_range"),
        ("safety", "drug_allergies"),  # Mandatory allergy question
        ("safety", "contact_allergies"),  # Mandatory sensitivity question
        ("temporal", "duration"),
        ("temporal", "evolution"),
        ("causative", "triggers"),
        ("therapeutic", "treatments"),
        ("symptomatic", "associated_symptoms"),
        ("hereditary", "family_history")
    ]
    
    for category, q_type in question_flow:
        question_id = f"{category}_{q_type}"
        
        if question_id not in answered_questions:
            question = await get_adaptive_question(category, q_type, context)
            
            if question is None:
                # Check if this is a mandatory question
                template_category = QUESTION_TEMPLATES.get(category, {})
                template = template_category.get(q_type)
                if template and template.get("mandatory", False):
                    # Mandatory questions cannot be skipped - return basic version
                    logging.warning(f"Mandatory question {question_id} failed AI generation - using fallback")
                    primary_diagnosis = context.get('primary_diagnosis', 'skin condition')
                    condition_type = primary_diagnosis.lower()
                    condition_name = primary_diagnosis.lower()
                    return {
                        "question_id": question_id,
                        "question_text": template["template"].format(condition_type=condition_type, condition_name=condition_name),
                        "options": template.get("base_options", []),
                        "rationale": template["rationale_template"].format(condition_type=condition_type, condition_name=condition_name),
                        "medical_importance": template["importance"],
                        "allow_multiple_selection": template.get("allow_multiple_selection", False),
                        "mandatory": True,
                        "allow_other_option": template.get("allow_other_option", False)
                    }
                else:
                    # Mark as skipped and continue for non-mandatory questions
                    answered_questions[question_id] = "skipped"
                    continue
                
            return question
    
    return None  # All questions completed

async def should_ask_adaptive_followup(
    question_id: str, 
    answer: Union[str, List[str]], 
    context: Dict[str, Any]
) -> Optional[Dict[str, Any]]:
    """
    Determine if an adaptive follow-up question should be asked.
    
    Args:
        question_id: The question that was answered
        answer: The user's answer
        context: Current context
        
    Returns:
        Follow-up question or None
    """
    
    logging.info(f"DEBUG: should_ask_adaptive_followup - context type: {type(context)}")
    logging.info(f"DEBUG: should_ask_adaptive_followup - context: {context}")
    
    primary_diagnosis = context.get('primary_diagnosis', 'condition')
    
    # Dynamic follow-up logic
    # Handle both single answers and multiple selections
    answer_text = ""
    if isinstance(answer, list):
        answer_text = " ".join(answer).lower()
    else:
        answer_text = answer.lower()
    
    if "treatments" in question_id and any(keyword in answer_text for keyword in ["multiple", "limited", "failed"]):
        logging.info("DEBUG: Generating treatment_effectiveness follow-up")
        treatment_options = await generate_ai_options("treatment_effectiveness", context)
        return {
            "question_id": "treatment_effectiveness",
            "question_text": f"Which approach has been most helpful for your {primary_diagnosis.lower()}, even if limited?",
            "options": treatment_options,
            "rationale": "Understanding partial treatment responses helps guide next steps.",
            "medical_importance": "medium"
        }
    
    if "evolution" in question_id and any(keyword in answer.lower() for keyword in ["rapidly", "worse", "quickly"]):
        # Generate AI-powered urgency options based on the specific condition
        logging.info("DEBUG: Generating progression_urgency follow-up")
        urgency_options = await generate_ai_options("progression_urgency", context)
        if not urgency_options:
            logging.error("Cannot generate safe urgency assessment options - skipping follow-up")
            return None
            
        return {
            "question_id": "progression_urgency", 
            "question_text": f"How quickly have you noticed this {primary_diagnosis.lower()} worsening?",
            "options": urgency_options,
            "rationale": f"Rapid progression of {primary_diagnosis.lower()} may indicate need for urgent attention.",
            "medical_importance": "high"
        }
    
    return None