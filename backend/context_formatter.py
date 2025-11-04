"""
Context formatting utilities for DermaDetectAISkinAI
Creates human-readable, well-structured prompts that models can easily parse
"""

from typing import Dict, List, Any, Optional
import logging

logger = logging.getLogger(__name__)

def format_question_answer_pairs(qa_pairs: List[Dict[str, Any]]) -> str:
    """
    Format question-answer pairs in a clean, readable format for model consumption.
    
    Args:
        qa_pairs: List of dictionaries containing question and answer data
        
    Returns:
        str: Clean, formatted Q&A text
    """
    if not qa_pairs:
        return "No previous questions have been answered."
    
    formatted_pairs = []
    
    for i, qa in enumerate(qa_pairs, 1):
        try:
            question_text = qa.get('question_text', 'Unknown question')
            answer = qa.get('answer', 'No answer provided')
            rationale = qa.get('rationale', '')
            
            # Clean formatting
            formatted_qa = f"""
Question {i}: {question_text}
Answer: {answer}"""
            
            if rationale:
                formatted_qa += f"\nPurpose: {rationale}"
                
            formatted_pairs.append(formatted_qa)
            
        except Exception as e:
            logger.error(f"Error formatting Q&A pair {i}: {e}")
            formatted_pairs.append(f"Question {i}: [Formatting error - question data corrupted]")
    
    return "\n" + "="*60 + "\n".join(formatted_pairs) + "\n" + "="*60

def format_answered_questions_summary(qa_pairs: List[Dict[str, Any]]) -> str:
    """
    Create a summary of previously answered questions for question generation context.
    
    Args:
        qa_pairs: List of question-answer pairs
        
    Returns:
        str: Summary of topics already covered
    """
    if not qa_pairs:
        return "No questions have been answered yet."
    
    topics_covered = []
    
    for qa in qa_pairs:
        try:
            question_text = qa.get('question_text', '')
            answer = qa.get('answer', '')
            
            # Create a concise summary
            topic_summary = f"• {question_text} → {answer}"
            topics_covered.append(topic_summary)
            
        except Exception as e:
            logger.error(f"Error creating question summary: {e}")
            topics_covered.append("• [Question summary error]")
    
    summary = f"""
PREVIOUSLY COVERED TOPICS ({len(topics_covered)} questions):
""" + "\n".join(topics_covered)
    
    return summary

def format_patient_context_clean(context: Dict[str, Any]) -> str:
    """
    Format patient context in a clean, medical-record style format.
    
    Args:
        context: Dictionary containing patient information
        
    Returns:
        str: Clean, structured patient context
    """
    if not context or not any(context.values()):
        return "No additional patient context provided."
    
    sections = []
    
    # Demographics
    demo_fields = ['patient_age', 'patient_gender', 'pregnancy_status']
    demo_info = []
    for field in demo_fields:
        if field in context and context[field]:
            clean_field = field.replace('patient_', '').replace('_', ' ').title()
            demo_info.append(f"{clean_field}: {context[field]}")
    
    if demo_info:
        sections.append("PATIENT DEMOGRAPHICS:\n" + "\n".join(f"• {info}" for info in demo_info))
    
    # Medical History
    medical_fields = ['drug_allergies', 'skin_sensitivities', 'family_history', 'previous_dermatologist']
    medical_info = []
    for field in medical_fields:
        if field in context and context[field]:
            clean_field = field.replace('_', ' ').title()
            medical_info.append(f"{clean_field}: {context[field]}")
    
    if medical_info:
        sections.append("MEDICAL HISTORY:\n" + "\n".join(f"• {info}" for info in medical_info))
    
    # Current Condition
    condition_fields = ['primary_concern_location', 'affected_areas', 'symptom_duration', 
                       'symptom_evolution', 'lesion_appearance', 'associated_symptoms']
    condition_info = []
    for field in condition_fields:
        if field in context and context[field]:
            clean_field = field.replace('_', ' ').title()
            condition_info.append(f"{clean_field}: {context[field]}")
    
    if condition_info:
        sections.append("CURRENT CONDITION:\n" + "\n".join(f"• {info}" for info in condition_info))
    
    # Environmental/Lifestyle
    env_fields = ['sun_exposure', 'known_triggers', 'current_medications', 'previous_treatments']
    env_info = []
    for field in env_fields:
        if field in context and context[field]:
            clean_field = field.replace('_', ' ').title()
            env_info.append(f"{clean_field}: {context[field]}")
    
    if env_info:
        sections.append("ENVIRONMENTAL/LIFESTYLE FACTORS:\n" + "\n".join(f"• {info}" for info in env_info))
    
    if not sections:
        return "No structured patient context available."
    
    return "\n\n".join(sections)

def format_diagnostic_context_clean(
    primary_diagnosis: str,
    confidence: str,
    differential_diagnoses: List[str],
    qa_pairs: List[Dict[str, Any]],
    patient_context: Dict[str, Any]
) -> str:
    """
    Create a clean, comprehensive diagnostic context for the model.
    
    Args:
        primary_diagnosis: Main diagnosis
        confidence: Confidence level
        differential_diagnoses: List of alternative diagnoses
        qa_pairs: Question-answer pairs
        patient_context: Patient information
        
    Returns:
        str: Well-formatted diagnostic context
    """
    
    context_sections = []
    
    # Primary Assessment
    assessment_section = f"""
INITIAL ASSESSMENT:
• Primary Diagnosis: {primary_diagnosis}
• Confidence Level: {confidence}
• Differential Diagnoses: {', '.join(differential_diagnoses) if differential_diagnoses else 'None specified'}
"""
    context_sections.append(assessment_section)
    
    # Patient Information
    patient_section = format_patient_context_clean(patient_context)
    context_sections.append(f"PATIENT INFORMATION:\n{patient_section}")
    
    # Q&A History
    qa_section = format_question_answer_pairs(qa_pairs)
    context_sections.append(f"FOLLOW-UP QUESTIONS & ANSWERS:{qa_section}")
    
    return "\n" + "="*80 + "\n".join(context_sections) + "\n" + "="*80

def extract_qa_pairs_from_responses(user_responses: str) -> List[Dict[str, Any]]:
    """
    Extract Q&A pairs from the messy user_responses string format.
    
    Args:
        user_responses: Raw user responses string
        
    Returns:
        List of cleaned Q&A pairs
    """
    qa_pairs = []
    
    try:
        # Split by Q: and A: patterns
        import re
        
        # Find Q: ... A: patterns
        qa_pattern = r"Q: ({.*?})\nA: ([^\n]+)"
        matches = re.findall(qa_pattern, user_responses, re.DOTALL)
        
        for q_dict_str, answer in matches:
            try:
                # Safely evaluate the question dictionary
                import ast
                question_dict = ast.literal_eval(q_dict_str)
                
                qa_pair = {
                    'question_text': question_dict.get('question_text', 'Unknown question'),
                    'answer': answer.strip(),
                    'rationale': question_dict.get('rationale', ''),
                    'question_id': question_dict.get('question_id', '')
                }
                qa_pairs.append(qa_pair)
                
            except Exception as e:
                logger.error(f"Error parsing question dict: {e}")
                # Fallback: extract question text with regex
                question_text_match = re.search(r"'question_text': '([^']+)'", q_dict_str)
                if question_text_match:
                    qa_pairs.append({
                        'question_text': question_text_match.group(1),
                        'answer': answer.strip(),
                        'rationale': '',
                        'question_id': 'unknown'
                    })
    
    except Exception as e:
        logger.error(f"Error extracting Q&A pairs: {e}")
    
    return qa_pairs
