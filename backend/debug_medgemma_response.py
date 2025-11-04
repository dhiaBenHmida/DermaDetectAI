import json
import os
from datetime import datetime
from typing import Dict, Any

def save_raw_response(response_text: str, prompt_type: str, context: Dict[str, Any] = None, parsed_result: Dict[str, Any] = None):
    """
    Save raw MedGemma response to a file for debugging purposes.
    
    Args:
        response_text: The raw response from MedGemma
        prompt_type: 'diagnosis' or 'treatment'
        context: The context passed to MedGemma
        parsed_result: The final parsed result (if successful)
    """
    
    # Create debug directory if it doesn't exist
    debug_dir = "debug_responses"
    if not os.path.exists(debug_dir):
        os.makedirs(debug_dir)
    
    # Generate filename with timestamp at the beginning for easy sorting
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"{debug_dir}/{timestamp}_medgemma_raw_response_{prompt_type}.json"
    
    # Prepare debug data
    debug_data = {
        "timestamp": datetime.now().isoformat(),
        "prompt_type": prompt_type,
        "context": context or {},
        "raw_response": response_text,
        "raw_response_length": len(response_text),
        "parsed_result": parsed_result,
        "parsing_success": parsed_result is not None and "error" not in parsed_result,
        "analysis": {
            "starts_with_json_block": response_text.strip().startswith('```json'),
            "ends_with_json_block": response_text.strip().endswith('```'),
            "contains_json_start": '{' in response_text,
            "contains_json_end": '}' in response_text,
            "brace_count_open": response_text.count('{'),
            "brace_count_close": response_text.count('}'),
            "quote_count": response_text.count('"'),
            "quote_count_even": response_text.count('"') % 2 == 0
        }
    }
    
    # Save to file
    try:
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(debug_data, f, indent=2, ensure_ascii=False)
        print(f"🔍 DEBUG: Raw MedGemma response saved to {filename}")
        return filename
    except Exception as e:
        print(f"❌ ERROR: Failed to save debug response: {e}")
        return None

def save_simple_raw_response(response_text: str, prompt_type: str = "unknown"):
    """
    Simple function to save just the raw response text to a file.
    
    Args:
        response_text: The raw response from MedGemma
        prompt_type: Type of prompt for filename
    """
    
    # Create debug directory if it doesn't exist
    debug_dir = "debug_responses"
    if not os.path.exists(debug_dir):
        os.makedirs(debug_dir)
    
    # Generate filename with timestamp at the beginning for easy sorting
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"{debug_dir}/{timestamp}_raw_response_{prompt_type}.txt"
    
    # Save raw text
    try:
        with open(filename, 'w', encoding='utf-8') as f:
            f.write("=" * 80 + "\n")
            f.write(f"MedGemma Raw Response - {prompt_type.upper()}\n")
            f.write(f"Timestamp: {datetime.now().isoformat()}\n")
            f.write(f"Length: {len(response_text)} characters\n")
            f.write("=" * 80 + "\n\n")
            f.write(response_text)
            f.write("\n\n" + "=" * 80 + "\n")
            f.write("END OF RESPONSE\n")
            f.write("=" * 80 + "\n")
        
        print(f"🔍 DEBUG: Raw response saved to {filename}")
        return filename
    except Exception as e:
        print(f"❌ ERROR: Failed to save raw response: {e}")
        return None

def save_runtime_prompt(prompt_type: str, formatted_prompt: Dict[str, Any], context: Dict[str, Any] = None):
    """
    Save the actual runtime prompt being sent to MedGemma for debugging and optimization.
    
    Args:
        prompt_type: Type of prompt for filename
        formatted_prompt: The formatted prompt dict with 'system' and 'user' keys
        context: The context passed to prompt formatting
    """
    
    # Create separate prompts directory 
    prompt_dir = "runtime_prompts"
    if not os.path.exists(prompt_dir):
        os.makedirs(prompt_dir)
    
    # Generate filename with timestamp at the beginning for easy sorting
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"{prompt_dir}/{timestamp}_runtime_prompt_{prompt_type}.txt"
    
    # Save runtime prompt
    try:
        with open(filename, 'w', encoding='utf-8') as f:
            f.write("=" * 80 + "\n")
            f.write(f"RUNTIME PROMPT - {prompt_type.upper()}\n")
            f.write(f"Timestamp: {datetime.now().isoformat()}\n")
            f.write("=" * 80 + "\n\n")
            
            f.write("=== SYSTEM PROMPT ===\n")
            f.write(formatted_prompt.get('system', 'N/A'))
            f.write("\n\n")
            
            f.write("=== USER PROMPT ===\n")
            f.write(formatted_prompt.get('user', 'N/A'))
            f.write("\n\n")
            
            if context:
                f.write("=== CONTEXT PROVIDED ===\n")
                f.write(json.dumps(context, indent=2, default=str))
                f.write("\n\n")
            
            f.write("=" * 80 + "\n")
            f.write("END OF RUNTIME PROMPT\n")
            f.write("=" * 80 + "\n")
        
        print(f"💾 DEBUG: Runtime prompt saved to {filename}")
        return filename
    except Exception as e:
        print(f"❌ ERROR: Failed to save runtime prompt: {e}")
        return None

def save_context_flow(context_type: str, context_data: Dict[str, Any], session_id: str = None):
    """
    Save the complete context flow data being passed to AI models for debugging.
    
    Args:
        context_type: Type of context (question_generation, diagnosis_refinement, etc.)
        context_data: The full context dictionary being passed
        session_id: Optional session ID for tracking
    """
    
    # Create separate context flow directory 
    context_dir = "context_flow_logs"
    if not os.path.exists(context_dir):
        os.makedirs(context_dir)
    
    # Generate filename with timestamp at the beginning for easy sorting
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    session_part = f"_{session_id}" if session_id else ""
    filename = f"{context_dir}/{timestamp}_context_{context_type}{session_part}.txt"
    
    # Save context flow
    try:
        with open(filename, 'w', encoding='utf-8') as f:
            f.write("=" * 80 + "\n")
            f.write(f"CONTEXT FLOW - {context_type.upper()}\n")
            f.write(f"Timestamp: {datetime.now().isoformat()}\n")
            if session_id:
                f.write(f"Session ID: {session_id}\n")
            f.write("=" * 80 + "\n\n")
            
            # Write each context field separately for easy analysis
            for key, value in context_data.items():
                f.write(f"=== {key.upper()} ===\n")
                if isinstance(value, (dict, list)):
                    f.write(json.dumps(value, indent=2, default=str))
                else:
                    f.write(str(value))
                f.write("\n\n")
            
            f.write("=" * 80 + "\n")
            f.write("END OF CONTEXT FLOW\n")
            f.write("=" * 80 + "\n")
        
        print(f"🔍 CONTEXT: Context flow saved to {filename}")
        return filename
    except Exception as e:
        print(f"❌ ERROR: Failed to save context flow: {e}")
        return None 