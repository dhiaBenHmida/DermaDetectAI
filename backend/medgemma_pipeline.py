import logging
import torch
import asyncio
from PIL import Image
from transformers import pipeline, BitsAndBytesConfig
from typing import Dict, Any, List
import os
import json
import re
import time
import multiprocessing
import gc
import psutil
from contextlib import contextmanager

# --- UPDATED: Global Manager Integration ---
# Import the global manager instead of creating local ThreadPoolExecutor
from global_medgemma_manager import global_medgemma_manager

# --- Performance Optimizations ---
# Import configuration settings
try:
    from config import TOKEN_LIMITS, ENABLE_PERFORMANCE_MONITORING, HF_MEDGEMMA_MODEL_ID, HF_TOKEN
    USE_CONFIG_TOKENS = True
    PERFORMANCE_MONITORING = ENABLE_PERFORMANCE_MONITORING
    HF_MODEL_ID = HF_MEDGEMMA_MODEL_ID
    AUTH_TOKEN = HF_TOKEN
except ImportError:
    # Fallback if config not available
    USE_CONFIG_TOKENS = False
    PERFORMANCE_MONITORING = True
    HF_MODEL_ID = "google/medgemma-4b-it"  # Use 4B model for accuracy
    AUTH_TOKEN = None  # No auth token in fallback

# ThreadPoolExecutor managed by GlobalMedGemmaManager

# Model caching and warming
medgemma_pipe = None
model_warmed_up = False

# --- GPU Memory Management Functions ---
def clear_gpu_memory():
    """Aggressively clear GPU memory cache and run garbage collection."""
    try:
        if torch.cuda.is_available():
            # Clear PyTorch GPU cache
            torch.cuda.empty_cache()
            torch.cuda.synchronize()  # Wait for all operations to complete
            
            # Get memory stats for logging
            allocated = torch.cuda.memory_allocated() / 1e9
            reserved = torch.cuda.memory_reserved() / 1e9
            logging.info(f"🧹 GPU Memory cleared - Allocated: {allocated:.2f}GB, Reserved: {reserved:.2f}GB")
        
        # Force Python garbage collection
        collected = gc.collect()
        logging.debug(f"🗑️ Garbage collected {collected} objects")
        
    except Exception as e:
        logging.warning(f"⚠️ Memory cleanup failed: {e}")

def get_memory_stats():
    """Get detailed memory statistics for monitoring."""
    stats = {}
    
    try:
        # GPU Memory
        if torch.cuda.is_available():
            device = torch.cuda.current_device()
            stats['gpu_allocated_gb'] = torch.cuda.memory_allocated(device) / 1e9
            stats['gpu_reserved_gb'] = torch.cuda.memory_reserved(device) / 1e9
            stats['gpu_max_allocated_gb'] = torch.cuda.max_memory_allocated(device) / 1e9
            stats['gpu_max_reserved_gb'] = torch.cuda.max_memory_reserved(device) / 1e9
        
        # System Memory
        memory = psutil.virtual_memory()
        stats['system_memory_used_gb'] = memory.used / 1e9
        stats['system_memory_percent'] = memory.percent
        
        # CPU Usage
        stats['cpu_percent'] = psutil.cpu_percent(interval=0.1)
        
    except Exception as e:
        logging.warning(f"Failed to get memory stats: {e}")
        stats['error'] = str(e)
    
    return stats

@contextmanager
def gpu_memory_context(operation_name: str = "inference"):
    """Context manager for automatic GPU memory management around operations."""
    start_stats = get_memory_stats()
    logging.info(f"🚀 Starting {operation_name} - GPU: {start_stats.get('gpu_allocated_gb', 0):.2f}GB")
    
    try:
        yield
    finally:
        # Always clean up memory after operation
        clear_gpu_memory()
        
        end_stats = get_memory_stats()
        logging.info(f"✅ Completed {operation_name} - GPU: {end_stats.get('gpu_allocated_gb', 0):.2f}GB")

def check_memory_pressure():
    """Check if system is under memory pressure and needs cleanup."""
    try:
        # Check GPU memory pressure
        if torch.cuda.is_available():
            allocated = torch.cuda.memory_allocated() / torch.cuda.get_device_properties(0).total_memory
            if allocated > 0.85:  # More than 85% GPU memory used
                logging.warning(f"🚨 High GPU memory usage: {allocated*100:.1f}%")
                return True
        
        # Check system memory pressure
        memory = psutil.virtual_memory()
        if memory.percent > 90:  # More than 90% system memory used
            logging.warning(f"🚨 High system memory usage: {memory.percent:.1f}%")
            return True
            
        return False
        
    except Exception as e:
        logging.warning(f"Failed to check memory pressure: {e}")
        return False

def is_medgemma_loaded():
    """Check if MedGemma model is loaded and ready."""
    global medgemma_pipe
    return medgemma_pipe is not None

def get_medgemma_pipe():
    """Get the loaded MedGemma pipeline, loading it if not already loaded."""
    global medgemma_pipe
    if medgemma_pipe is None:
        logging.info("MedGemma model not loaded, attempting to load...")
        load_medgemma_model()
    return medgemma_pipe

# Performance monitoring
inference_times = []

def log_performance_stats():
    """Log performance statistics."""
    if PERFORMANCE_MONITORING and inference_times:
        avg_time = sum(inference_times) / len(inference_times)
        min_time = min(inference_times)
        max_time = max(inference_times)
        recent_avg = sum(inference_times[-10:]) / min(10, len(inference_times))
        max_workers = global_medgemma_manager.max_workers
        logging.info(f"MedGemma Performance Stats: Avg={avg_time:.2f}s, Recent={recent_avg:.2f}s, Min={min_time:.2f}s, Max={max_time:.2f}s (n={len(inference_times)}, workers={max_workers})")

# --- Model Loading with Optimization ---
def load_medgemma_model(model_dir: str = "MedGemma"):
    """Loads the MedGemma image-text-to-text pipeline with performance optimizations.
    
    First attempts to load from local directory, then falls back to Hugging Face if local model not found.
    This ensures compatibility with both local and DigitalOcean deployments.
    """
    global medgemma_pipe, model_warmed_up
    
    logging.info(f"MedGemma Loading Process Started (Performance Optimized)")
    logging.info(f"Model directory: {model_dir}")
    logging.info(f"Current medgemma_pipe status: {'Loaded' if medgemma_pipe is not None else 'Not loaded'}")
    max_workers = global_medgemma_manager.max_workers
    logging.info(f"Thread pool workers: {max_workers}")
    
    if medgemma_pipe is not None:
        logging.info("MedGemma model already loaded - skipping reload.")
        return

    # First, try to load from local directory
    model_source = "local"
    model_path = model_dir

    try:
        full_path = os.path.abspath(model_dir)
        logging.info(f"Attempting local model loading from: {full_path}")
        logging.info(f"Directory exists: {os.path.exists(full_path)}")
        
        # Check if local model exists and has required files
        # FORCE HF FALLBACK: Always consider local model unavailable for this deployment
        local_model_available = False  # Force HF usage per Big Daddy's request
        if os.path.exists(full_path):
            files = os.listdir(full_path)
            logging.info(f"Files in directory: {len(files)} files found")
            key_files = ['config.json', 'tokenizer.json', 'model.safetensors.index.json']
            missing_files = []
            for key_file in key_files:
                exists = key_file in files
                logging.info(f"  - {key_file}: {'Found' if exists else 'Missing'}")
                if not exists:
                    missing_files.append(key_file)
            
            # Keep original logic for future use, but force HF for now
            original_local_available = len(missing_files) == 0
            if not original_local_available:
                logging.warning(f"Local model incomplete. Missing files: {missing_files}")
            logging.info("FORCING HUGGING FACE: Skipping local model per deployment request")
        else:
            logging.warning(f"Local model directory does not exist: {full_path}")
        
        # If local model not available, switch to Hugging Face
        if not local_model_available:
            logging.info("Local model not available, switching to Hugging Face Hub")
            model_source = "huggingface"
            model_path = HF_MODEL_ID
            logging.info(f"Using Hugging Face model: {model_path}")
            if AUTH_TOKEN:
                logging.info("Using authentication token for Hugging Face Hub")
            else:
                logging.warning("No authentication token available for Hugging Face Hub")
            
        logging.info(f"Starting MedGemma pipeline initialization...")
        
        # Performance optimizations
        os.environ['TOKENIZERS_PARALLELISM'] = 'true'  # Enable tokenizer parallelism
        torch.set_num_threads(min(4, multiprocessing.cpu_count()))  # Optimize CPU usage
        
        logging.info(f"Performance flags enabled")
        
        # Check CUDA availability - GPU REQUIRED, NO CPU FALLBACK
        cuda_available = torch.cuda.is_available()
        logging.info(f"CUDA availability check: {cuda_available}")
        
        if not cuda_available:
            error_msg = "❌ GPU REQUIRED: CUDA not available. MedGemma 4B requires GPU. System cannot function without GPU."
            logging.error(error_msg)
            raise RuntimeError(error_msg)
            
        logging.info("🚀 GPU-ONLY MODE: Using CUDA configuration with aggressive optimizations")
        device = "cuda"
            
        # AGGRESSIVE GPU optimizations for RTX 4000 ADA + MedGemma 4B model
        torch.backends.cudnn.enabled = True
        torch.backends.cudnn.benchmark = True
        torch.backends.cudnn.deterministic = False
        
        # Enhanced CUDA memory optimizations for MedGemma 4B
        torch.cuda.empty_cache()
        torch.cuda.set_per_process_memory_fraction(0.9)  # Use 90% of GPU memory (18GB of 20GB)
        
        # Advanced environment optimizations for MedGemma performance
        os.environ['PYTORCH_CUDA_ALLOC_CONF'] = 'max_split_size_mb:1024'
        os.environ['CUDA_LAUNCH_BLOCKING'] = '0'  # Async CUDA for speed
        os.environ['PYTORCH_JIT'] = '1'  # Enable JIT compilation
        os.environ['TORCH_CUDNN_V8_API_ENABLED'] = '1'  # Use CuDNN v8 optimizations
        
        # Additional performance optimizations for transformer models
        torch.set_float32_matmul_precision('medium')  # Balance speed vs precision
        
        # Enhanced 4-bit quantization for maximum speed
        quantization_config = BitsAndBytesConfig(
                load_in_4bit=True,
            bnb_4bit_compute_dtype=torch.bfloat16,
            bnb_4bit_use_double_quant=True,  # Extra compression for speed
            bnb_4bit_quant_type="nf4",      # Best quantization for speed
            bnb_4bit_quant_storage=torch.bfloat16
            )
            
            # Check GPU memory
        gpu_memory = torch.cuda.get_device_properties(0).total_memory / 1e9
        logging.info(f"🎯 GPU Memory: {gpu_memory:.1f}GB available for 4B model")
        
        logging.info(f"Device: {device}")
        
        logging.info(f"Creating optimized Transformers pipeline from {model_source}...")
        
        # GPU-ONLY pipeline configuration for 4B model - Optimized for MedGemma performance
        pipeline_kwargs = {
            "task": "image-text-to-text",
            "model": model_path,
            "torch_dtype": torch.bfloat16,
            "device_map": "auto",  # Automatic GPU placement
            "trust_remote_code": True,
            "attn_implementation": "sdpa",  # Scaled Dot Product Attention for efficiency
            "model_kwargs": {
                "quantization_config": quantization_config,
                "low_cpu_mem_usage": True,
                "attn_implementation": "sdpa",  # Optimized attention
            }
        }
        
        # Add authentication token for Hugging Face models
        if model_source == "huggingface" and AUTH_TOKEN:
            pipeline_kwargs["token"] = AUTH_TOKEN
            
        medgemma_pipe = pipeline(**pipeline_kwargs)
        
        logging.info(f"MedGemma pipeline created successfully from {model_source}!")
        if medgemma_pipe and hasattr(medgemma_pipe, 'model') and hasattr(medgemma_pipe.model, 'config'):
            logging.info(f"Model configured with attention implementation: {medgemma_pipe.model.config._attn_implementation}")
            # Check for quantization safely
            is_quantized = hasattr(medgemma_pipe.model, 'is_quantized') and medgemma_pipe.model.is_quantized
            logging.info(f"Model loaded with quantization: {'4-bit' if is_quantized else 'No'}")

        # Compile the MedGemma 4B model for maximum performance on RTX 4000 ADA
        logging.info("🔧 Compiling MedGemma 4B model with torch.compile() for 20-30% speed boost...")
        try:
            # Aggressive compilation optimized for MedGemma 4B inference speed
            medgemma_pipe.model = torch.compile(
                medgemma_pipe.model, 
                mode="max-autotune",    # Maximum optimization for inference
                fullgraph=False,        # Allow graph breaks for stability
                dynamic=False           # Static shapes for better optimization
            )
            logging.info("✅ MedGemma 4B model compilation successful! Expected 20-30% speed improvement.")
        except Exception as compile_error:
            logging.error(f"❌ MedGemma model compilation failed: {compile_error}")
            # NO FALLBACK - Compilation failure is a critical error
            raise RuntimeError(f"MedGemma model compilation failed: {compile_error}. System requires successful compilation.")

        logging.info(f"Pipeline object type: {type(medgemma_pipe)}")
        
        # Warm up the model for better first-request performance
        logging.info("Warming up model for optimal performance...")
        try:
            warmup_model()
            model_warmed_up = True
            logging.info("Model warmed up successfully!")
        except Exception as warmup_error:
            logging.warning(f"Model warmup failed (non-critical): {warmup_error}")
            
    except Exception as e:
        logging.error(f"CRITICAL: Failed to load MedGemma pipeline: {type(e).__name__}")
        logging.error(f"Error details: {str(e)}")
        
        import traceback
        error_traceback = traceback.format_exc()
        logging.error(f"Full traceback:\n{error_traceback}")
        
        medgemma_pipe = None
    finally:
        final_status = "Loaded successfully" if medgemma_pipe is not None else "Failed to load"
        logging.info(f"MedGemma Loading Process Complete: {final_status}")
        
        if medgemma_pipe is not None:
            logging.info("MedGemma is now ready for high-performance PortfolioSkinAI Core AI Pipeline!")
        else:
            logging.warning("MedGemma unavailable - analysis will be limited to Stage 1 only")

def warmup_model():
    """Warm up the model with a dummy inference to improve first-request performance."""
    if medgemma_pipe is None:
        return
    
    with gpu_memory_context("model warmup"):
        try:
            # Create a small dummy image (1x1 pixel)
            dummy_image = Image.new('RGB', (1, 1), color='white')
            
            # Simple warmup message
            messages = [
                {"role": "user", "content": [
                    {"type": "text", "text": "Warmup"},
                    {"type": "image", "image": dummy_image}
                ]}
            ]
            
            # Quick warmup inference
            medgemma_pipe(text=messages, max_new_tokens=10, do_sample=False)
            logging.info("✅ Model warmup completed successfully")
            
        except Exception as e:
            logging.warning(f"⚠️ Model warmup failed (non-critical): {e}")
        finally:
            # Clean up dummy image
            dummy_image = None

# --- Patient Context Template ---
PATIENT_CONTEXT_TEMPLATE = """**Generic Patient Medical Context:**
- Age: {patient_age}
- Gender: {patient_gender}
- Other relevant patient information: {other_info}"""

# --- Individual, Targeted Prompts for Chaining ---
TARGETED_PROMPTS = {
    "generic_assessment": {
        "system": "You are an AI assistant. Provide a generic assessment based on the input.",
        "user": """**Input Context:**
{patient_context}
**Instructions:**
Provide a generic assessment.
"""
    }
}

# --- Enhanced Prompt Definitions with Image Quality Assessment ---
JSON_PROMPTS = {
    "initial_assessment": {
        "system": "You are an AI assistant. Provide a generic initial assessment based on the input.",
        "user": """**Input Context:**
{patient_context}
**Instructions:**
Provide a generic initial assessment.
"""
    },
    "diagnosis": {
        "system": "You are an AI assistant. Provide a generic diagnosis based on the input.",
        "user": """**Input Context:**
{patient_context}
**Instructions:**
Provide a generic diagnosis.
"""
    },
    "question_generation": {
        "system": "You are an AI assistant. Generate generic questions based on the input.",
        "user": """**Input Context:**
{patient_context}
**Instructions:**
Generate generic questions.
"""
    },
    "treatment": {
        "system": "You are an AI assistant. Provide generic treatment recommendations based on the input.",
        "user": """**Input Context:**
{patient_context}
**Instructions:**
Provide generic treatment recommendations.
"""
    }
}

# --- Helper Functions ---
def detect_generation_corruption(text: str) -> bool:
    """
    Detects if the generated text contains repetitive loops or corruption.
    
    Args:
        text: The generated text to check
        
    Returns:
        True if corruption is detected, False otherwise
    """
    # Check for excessive repetition of short phrases
    words = text.split()
    if len(words) < 10:
        return False
    
    # Check for patterns like "to, to, to, to, to..."
    last_50_words = words[-50:] if len(words) >= 50 else words
    
    # Count occurrences of each word in the last portion
    word_counts = {}
    for word in last_50_words:
        word_counts[word] = word_counts.get(word, 0) + 1
    
    # If any single word appears more than 20 times in the last 50 words, it's likely corruption
    for word, count in word_counts.items():
        if count > 20:
            logging.warning(f"Detected excessive repetition of word '{word}' ({count} times)")
            return True
    
    # Check for repeating patterns like "to, to, to,"
    text_lower = text.lower()
    common_patterns = [", to, to, to,", ", and, and, and,", ", with, with, with,", ", the, the, the,"]
    for pattern in common_patterns:
        if pattern in text_lower:
            logging.warning(f"Detected repetitive pattern: {pattern}")
            return True
    
    return False

# --- Helper functions for treatment adaptation ---

def extract_age_considerations(context: Dict[str, Any]) -> str:
    """Extract age-related treatment considerations from user responses."""
    user_responses = context.get('user_responses', '')
    
    if 'under 18' in user_responses.lower():
        return "Pediatric patient - avoid retinoids, limit steroid potency, consider parental supervision"
    elif '18-25' in user_responses.lower():
        return "Young adult - can use most treatments, may prefer oral options for compliance"
    elif '25-45' in user_responses.lower():
        return "Adult - full treatment options available, consider pregnancy precautions for females"
    elif 'over 45' in user_responses.lower():
        return "Mature adult - may have sensitive skin, consider gentler formulations"
    
    return "Age not specified - use standard adult recommendations"

def extract_allergy_restrictions(context: Dict[str, Any]) -> str:
    """Extract allergy restrictions from user responses dynamically."""
    user_responses = context.get('user_responses', '')
    
    if 'no known allergies' in user_responses.lower() or 'no allergies' in user_responses.lower():
        return "No reported drug allergies - all treatment options available"
    
    # Return the raw allergy information for AI processing
    allergy_info = []
    
    # Extract allergy-related responses
    lines = user_responses.split('\n')
    for line in lines:
        if any(keyword in line.lower() for keyword in ['allerg', 'sensitiv', 'reaction', 'avoid']):
            allergy_info.append(line.strip())
    
    if allergy_info:
        return "PATIENT ALLERGIES: " + "; ".join(allergy_info)
    
    return "No specific drug allergies reported - use standard precautions"

async def filter_active_agents_by_safety(active_agents: List[str], allergy_restrictions: str, age_considerations: str) -> List[str]:
    """AI-powered filtering of active agents based on safety considerations."""
    if not active_agents:
        return []
    
    # Check MedGemma availability
    try:
        import medgemma_pipeline
        if medgemma_pipeline.medgemma_pipe is None:
            logging.warning("MedGemma not available for safety filtering - returning all agents")
            return active_agents
    except Exception:
        logging.warning("MedGemma not available for safety filtering - returning all agents")
        return active_agents
    
    # Use AI to determine which agents are safe
    safety_prompt = f"""Given these active treatment agents: {', '.join(active_agents)}

PATIENT SAFETY PROFILE:
Age considerations: {age_considerations}
Allergy information: {allergy_restrictions}

Analyze each agent for safety based on the patient profile above. Return ONLY a JSON array containing the names of SAFE agents that can be used for this patient.

CRITICAL: If an agent has any contraindication based on age or allergies, EXCLUDE it completely.

Return format: ["safe_agent1", "safe_agent2", "safe_agent3"]

Your response must be ONLY the JSON array, nothing else."""
    
    # Create a text-only generation context for safety filtering
    try:
        def safety_filter_generator():
            import medgemma_pipeline
            
            # Get the underlying model and tokenizer
            model = medgemma_pipeline.medgemma_pipe.model
            tokenizer = medgemma_pipeline.medgemma_pipe.tokenizer
            
            # Encode the prompt
            inputs = tokenizer(safety_prompt, return_tensors="pt", padding=True, truncation=True)
            
            # Move to device
            device = next(model.parameters()).device
            inputs = {k: v.to(device) for k, v in inputs.items()}
            
            # Generate
            with torch.no_grad():
                outputs = model.generate(
                    **inputs,
                    max_new_tokens=200,
                    do_sample=True,
                    temperature=0.3,
                    top_p=0.9,
                    pad_token_id=tokenizer.eos_token_id
                )
            
            # Decode
            input_length = inputs['input_ids'].shape[1]
            generated_text = tokenizer.decode(outputs[0][input_length:], skip_special_tokens=True)
            
            return generated_text
        
        import asyncio
        from concurrent.futures import ThreadPoolExecutor
        
        thread_pool_executor = ThreadPoolExecutor(max_workers=2)
        loop = asyncio.get_running_loop()
        ai_response = await loop.run_in_executor(thread_pool_executor, safety_filter_generator)
        
        # Parse the AI response to extract safe agents
        import json
        import re
        
        # Find JSON array in response - ensure ai_response is a string
        if not isinstance(ai_response, str):
            logging.error(f"❌ INVALID AI RESPONSE TYPE: Expected string, got {type(ai_response)}: {ai_response}")
            raise TypeError(f"AI response must be string, got {type(ai_response)}")
        
        json_match = re.search(r'\[([^\]]+)\]', ai_response)
        if json_match:
            try:
                safe_agents = json.loads(json_match.group(0))
                
                # Validate that returned agents are in the original list
                filtered_agents = [agent for agent in safe_agents if agent in active_agents]
                
                logging.info(f"AI safety filtering: {len(active_agents)} -> {len(filtered_agents)} agents")
                return filtered_agents
                
            except json.JSONDecodeError:
                logging.error("Failed to parse AI safety filtering response")
        
        # If AI filtering fails, return all agents with warning
        logging.warning("AI safety filtering failed - returning all agents")
        return active_agents
        
    except Exception as e:
        logging.error(f"Error in AI safety filtering: {e}")
        return active_agents

# --- UPDATED: High-Performance Core Analysis Logic with Global Manager ---
async def run_medgemma_analysis(
    image: Image.Image, 
    prompt_type: str, 
    context: Dict[str, Any],
    session_id: str = None
) -> Dict[str, Any]:
    """
    Runs high-performance analysis using the MedGemma pipeline with Global Manager.
    
    UPDATED: Now uses GlobalMedGemmaManager for resource management and thread pooling.
    """
    logging.info(f"🎯 Starting {prompt_type} analysis via GlobalMedGemmaManager")
    
    try:
        # Use the unified pipeline through global manager
        from unified_medgemma_pipeline import UnifiedMedGemmaPipeline
        
        # Get the singleton pipeline instance and call directly
        pipeline_instance = UnifiedMedGemmaPipeline()
        
        # Call the async method directly
        raw_result = await pipeline_instance.run_analysis(
            image=image,
            prompt_type=prompt_type,
            context=context
        )
        
        logging.info(f"✅ {prompt_type} analysis completed via global manager")
        return raw_result
        
    except Exception as e:
        logging.error(f"❌ Global manager analysis failed: {e}")
        # Return error in expected format
        return {"error": f"Analysis failed: {e}"}

# Legacy function removed - using unified pipeline only

def extract_and_parse_json(text: str) -> Dict[str, Any]:
    """
    Extracts and parses a JSON object or array from a string using a robust, multi-stage process.
    """
    logging.info("--- STARTING JSON EXTRACTION ---")
    
    # 0. Type safety check
    if not isinstance(text, str):
        logging.error(f"ERROR: extract_and_parse_json received non-string: {type(text)} = {text}")
        return {"error": f"Expected string, got {type(text)}"}
    
    logging.info(f"RAW TEXT RECEIVED (first 500 chars): {text[:500]}")

    # 1. Remove markdown code blocks
    text = re.sub(r'```json\s*', '', text)
    text = re.sub(r'```', '', text)
    text = text.strip()
    logging.info(f"TEXT AFTER MARKDOWN STRIP (first 500 chars): {text[:500]}")

    # 2. Find the start of the JSON (either '[' or '{')
    start_bracket = text.find('[')
    start_brace = text.find('{')
    
    start_pos = -1
    if start_bracket != -1 and start_brace != -1:
        start_pos = min(start_bracket, start_brace)
    elif start_bracket != -1:
        start_pos = start_bracket
    else:
        start_pos = start_brace
        
    if start_pos == -1:
        logging.error("No JSON object or array found.")
        return {"error": "No JSON object or array found"}

    # 3. Extract the text from the start of the JSON
    json_text = text[start_pos:]

    # 4. Find the matching closing bracket/brace
    if json_text.startswith('{'):
        end_char = '}'
        open_char = '{'
    else:
        end_char = ']'
        open_char = '['
        
    balance = 0
    end_pos = -1
    for i, char in enumerate(json_text):
        if char == open_char:
            balance += 1
        elif char == end_char:
            balance -= 1
            if balance == 0:
                end_pos = i
                break
    
    if end_pos == -1:
        logging.error("Mismatched JSON braces or brackets found.")
        return {"error": "Mismatched JSON braces or brackets"}

    # 5. Extract the final JSON string
    final_json_str = json_text[:end_pos + 1]
    logging.info(f"FINAL EXTRACTED JSON STRING (first 500 chars): {final_json_str[:500]}")

    # 6. Parse the cleaned JSON
    try:
        parsed_data = json.loads(final_json_str)
        logging.info(f"SUCCESS: JSON parsed successfully. Type: {type(parsed_data)}")
        logging.info("--- ENDING JSON EXTRACTION ---")
        return parsed_data
    except json.JSONDecodeError as e:
        logging.error(f"Final JSON parse failed: {e}")
        logging.info("--- ENDING JSON EXTRACTION (WITH ERROR) ---")
        return {"error": "Failed to parse cleaned JSON", "details": str(e)}

def get_memory_status():
    """Get current memory status for monitoring endpoint."""
    stats = get_memory_stats()
    
    # Add inference-specific stats
    if hasattr(get_memory_status, 'inference_count'):
        get_memory_status.inference_count += 1
    else:
        get_memory_status.inference_count = 1
    
    stats['total_inferences'] = get_memory_status.inference_count
    stats['model_loaded'] = medgemma_pipe is not None
    stats['model_warmed_up'] = model_warmed_up
    
    return stats

def shutdown_executor():
    """
    UPDATED: Shuts down the global MedGemma manager.
    """
    logging.info("🛑 Shutting down MedGemma via GlobalMedGemmaManager...")
    log_performance_stats()  # Final performance report
    
    try:
        # Shutdown through global manager
        global_medgemma_manager.shutdown()
        logging.info("✅ GlobalMedGemmaManager shutdown completed")
    except Exception as e:
        logging.error(f"❌ GlobalMedGemmaManager shutdown error: {e}")
    
    # Final memory cleanup
    clear_gpu_memory()
    logging.info("🧹 Final memory cleanup completed.")

# Legacy shutdown function removed - using global manager only 