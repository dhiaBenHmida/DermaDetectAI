import joblib
import mediapipe as mp # Reverted to top-level import
# from mediapipe.python.solutions import face_mesh as mp_face_mesh_solution
import tensorflow as tf # Keep if foundation model might use TF

# Configure TensorFlow for optimal performance BEFORE any TF operations
try:
    tf.config.threading.set_inter_op_parallelism_threads(1)
    tf.config.threading.set_intra_op_parallelism_threads(1)
    tf.config.run_functions_eagerly(False)
    print("TensorFlow optimized for single-threaded CPU inference")
except RuntimeError as e:
    print(f"TensorFlow already initialized, skipping threading config: {e}")
from tensorflow.keras.layers import TFSMLayer # Import TFSMLayer
import os # Added for path checking
import numpy as np
from config import (CLASSIFIER_PATH, LABEL_ENCODER_PATH, 
                    COMBINED_CLASSIFIER_FULL_PATH, COMBINED_ENCODER_FULL_PATH,
                    HF_DERM_MODEL_ID, HF_TOKEN) # Import new paths, HF_DERM_MODEL_ID & HF_TOKEN
from tensorflow.keras.utils import img_to_array, load_img # Use tf.keras.utils
import logging
from typing import Dict, List, Optional, Any # Add typing imports

# Import transformers library - Removed as unused
# from transformers import TFAutoModel
# Import specific Hugging Face Hub functions
from huggingface_hub import hf_hub_download, from_pretrained_keras, snapshot_download # Add snapshot_download

# Setup logging
logger = logging.getLogger(__name__)

# --- Global variables for loaded models ---
skin_classifier = None
label_encoder = None
foundation_model = None  # Explicitly initialized to None
face_mesh = None # Added face_mesh global variable
combined_classifier_full = None  # Initialize new globals
combined_encoder_full = None

def is_foundation_model_loaded():
    """Check if foundation model is loaded and ready."""
    global foundation_model
    return foundation_model is not None

def get_foundation_model():
    """Get the loaded foundation model, loading it if not already loaded."""
    global foundation_model
    if foundation_model is None:
        logger.info("Foundation model not loaded, attempting to load from Hugging Face...")
        load_foundation_model_from_hf()
    return foundation_model

# --- Load Skin Classifier --- 
def load_skin_classifier(path: str):
    """Loads the skin classifier model from the specified path."""
    try:
        model = joblib.load(path)
        print(f"✅ Classifier loaded successfully from {path}")
        # Try printing the classes the classifier knows about
        if hasattr(model, 'classes_'):
             # Ensure classes_ is printed. Let's limit length if it's huge.
             class_list = model.classes_
             print(f"   - Classifier classes: (Count: {len(class_list)}) {class_list[:10]} ...") 
        else:
             print("   - Classifier object does not have 'classes_' attribute.")
        return model
    except FileNotFoundError:
        print(f"⚠️ Error: Classifier model file not found at {path}.")
        print("   Analysis will proceed without skin condition classification.")
        return None
    except Exception as e:
        print(f"❌ Error loading classifier model from {path}: {e}")
        return None

# --- Load Label Encoder --- 
def load_label_encoder(path: str):
    """Loads the label encoder corresponding to the classifier."""
    try:
        encoder = joblib.load(path)
        print(f"✅ Label Encoder loaded successfully from {path}")
        if hasattr(encoder, 'classes_'):
             # Ensure classes_ is printed. Let's limit length if it's huge.
             class_list = encoder.classes_
             print(f"   - Encoder classes: (Count: {len(class_list)}) {class_list[:10]} ...")
        return encoder
    except FileNotFoundError:
        print(f"⚠️ Error: Label encoder file not found at {path}.")
        print("   Condition names might not be correctly mapped.")
        return None
    except Exception as e:
        print(f"❌ Error loading label encoder from {path}: {e}")
        return None

# --- Initialize Mediapipe Face Mesh --- 
def initialize_face_mesh():
    """Initializes and returns the Mediapipe Face Mesh model."""
    try:
        # Reverted to using mp.solutions
        mp_face_mesh = mp.solutions.face_mesh
        # Configure Face Mesh: static_image_mode=True is good for processing individual images.
        # max_num_faces=1 assumes one face per image for analysis.
        # refine_landmarks=True provides more detailed landmarks around eyes and lips.
        # min_detection_confidence controls sensitivity.
        face_mesh_model = mp_face_mesh.FaceMesh(
            static_image_mode=True,
            max_num_faces=1,
            refine_landmarks=True,
            min_detection_confidence=0.5
        )
        print("✅ Mediapipe Face Mesh initialized successfully.")
        return face_mesh_model
    except Exception as e:
        print(f"❌ Error initializing Mediapipe Face Mesh: {e}")
        return None

# --- Load essential models on module import (non-blocking only) --- 
# The actual loading is now deferred to the load_classifier_and_encoder function
# which is called during app startup. This makes behavior more predictable.
print("--- ML Models Module Loaded ---")
print("DEBUG - Deferring model loading to application startup.")
# print("DEBUG - Loading skin_classifier from", CLASSIFIER_PATH)
# skin_classifier = load_skin_classifier(CLASSIFIER_PATH)
# print("DEBUG - Loading label_encoder from", LABEL_ENCODER_PATH)
# label_encoder = load_label_encoder(LABEL_ENCODER_PATH)
face_mesh = initialize_face_mesh() # This one is quick, can stay here.
# print("--- Essential ML Model Loading Complete --- ")

# --- Load combined models (non-blocking) ---
# print("--- Loading Combined Full Models --- ")
# print("DEBUG - Loading combined_classifier_full from", COMBINED_CLASSIFIER_FULL_PATH)
# combined_classifier_full = load_skin_classifier(COMBINED_CLASSIFIER_FULL_PATH)
# print("DEBUG - Loading combined_encoder_full from", COMBINED_ENCODER_FULL_PATH)
# combined_encoder_full = load_label_encoder(COMBINED_ENCODER_FULL_PATH)

# Note: Foundation model will be loaded asynchronously during app startup
def load_classifier_and_encoder():
    """Loads all joblib-based classifiers and encoders from paths in config."""
    global skin_classifier, label_encoder, combined_classifier_full, combined_encoder_full
    
    logger.info("--- Loading All Joblib Models ---")
    try:
        # Load standard models
        logger.info(f"Attempting to load standard classifier from: {CLASSIFIER_PATH}")
        if os.path.exists(CLASSIFIER_PATH):
            skin_classifier = joblib.load(CLASSIFIER_PATH)
            logger.info(f"✅ Standard skin classifier loaded successfully.")
        else:
            logger.error(f"❌ Classifier file not found at {CLASSIFIER_PATH}")
            skin_classifier = None
            
        logger.info(f"Attempting to load standard encoder from: {LABEL_ENCODER_PATH}")
        if os.path.exists(LABEL_ENCODER_PATH):
            label_encoder = joblib.load(LABEL_ENCODER_PATH)
            logger.info(f"✅ Standard label encoder loaded successfully.")
        else:
            logger.error(f"❌ Label encoder file not found at {LABEL_ENCODER_PATH}")
            label_encoder = None
            
        # Load combined full models
        logger.info(f"Attempting to load combined classifier from: {COMBINED_CLASSIFIER_FULL_PATH}")
        if os.path.exists(COMBINED_CLASSIFIER_FULL_PATH):
            combined_classifier_full = joblib.load(COMBINED_CLASSIFIER_FULL_PATH)
            logger.info(f"✅ Combined full classifier loaded successfully.")
        else:
            logger.error(f"❌ Combined classifier not found at {COMBINED_CLASSIFIER_FULL_PATH}")
            combined_classifier_full = None

        logger.info(f"Attempting to load combined encoder from: {COMBINED_ENCODER_FULL_PATH}")
        if os.path.exists(COMBINED_ENCODER_FULL_PATH):
            combined_encoder_full = joblib.load(COMBINED_ENCODER_FULL_PATH)
            logger.info(f"✅ Combined full encoder loaded successfully.")
        else:
            logger.error(f"❌ Combined encoder not found at {COMBINED_ENCODER_FULL_PATH}")
            combined_encoder_full = None

    except Exception as e:
        logger.exception(f"❌ CRITICAL error during joblib model loading: {e}")
        # Ensure all models are None on critical failure
        skin_classifier = None
        label_encoder = None
        combined_classifier_full = None
        combined_encoder_full = None
    
    logger.info("--- Joblib Model Loading Complete ---")

# --- Feature Extraction / Usage Functions ---

def load_foundation_model_from_hf(force_reload=False):
    """Loads the foundation model from a remote hub using snapshot_download and TFSMLayer.
    
    Args:
        force_reload: If True, reloads the model even if already loaded
    """
    global foundation_model
    
    # Check if model is already loaded and force_reload is False
    if foundation_model is not None and not force_reload:
        logger.info("Foundation model already loaded - skipping reload.")
        return foundation_model
    try:
        # Check if foundation_model is already defined
        print(f"DEBUG - Before loading, foundation_model is: {'None' if foundation_model is None else 'Defined'}")
        
        # logger.info(f"Attempting to load TF SavedModel '{HF_DERM_MODEL_ID}' from Hugging Face Hub...") # Removed specific ID log
        logger.info("Attempting to load TF SavedModel foundation model from remote hub...") # Generic log
        
        # Set TF log level to avoid excessive messages during download/load
        tf_original_log_level = tf.get_logger().level
        tf.get_logger().setLevel(logging.ERROR) 
        
        # Use authentication token from config
        auth_token = HF_TOKEN
        if auth_token:
            logger.info("Using authentication token for remote hub.") # Generic log
        else:
            logger.warning("No authentication token (HTOKEN) found in environment variables for remote hub.") # Generic log
            
        # 1. Download the model snapshot (gets the local path)
        logger.info("Downloading foundation model snapshot...") # Generic download message
        local_model_path = snapshot_download(
            repo_id=HF_DERM_MODEL_ID, 
            use_auth_token=auth_token
        )
        logger.info(f"Foundation model downloaded to cache") # Generic path info

        # 2. Load the SavedModel as a TFSMLayer
        logger.info("Loading foundation model as TFSMLayer...") # Generic loading message
        foundation_model = TFSMLayer(local_model_path, call_endpoint='serving_default')
        
        # Add debug print to verify assignment
        print(f"DEBUG - After loading, foundation_model is: {'None' if foundation_model is None else 'Successfully loaded'}")
            
        # Restore original TF log level
        tf.get_logger().setLevel(tf_original_log_level)

        # logger.info(f"TF SavedModel '{HF_DERM_MODEL_ID}' loaded successfully as TFSMLayer.") # Removed specific ID log
        logger.info("Foundation model loaded successfully as TFSMLayer.") # Generic success message
        
        # Return the foundation_model explicitly (helpful for testing the return value)
        return foundation_model
        
    except ImportError:
         logger.exception("Required libraries not found. Cannot load foundation model.") # Generic log
         foundation_model = None
         print("DEBUG - Set foundation_model to None due to ImportError")
         return None
    except Exception as e:
        logger.exception(f"Error loading foundation model from remote hub: {e}") # Generic log
        foundation_model = None
        print("DEBUG - Set foundation_model to None due to Exception")
        # Restore original TF log level in case of error too
        try:
             tf.get_logger().setLevel(tf_original_log_level)
        except NameError: # If tf_original_log_level wasn't defined due to early error
             pass
        return None

# --- Feature Extraction / Usage Functions (Ensure they use the global model) ---

def get_foundation_model_embedding(image_path: str | bytes) -> Optional[np.ndarray]:
    """Generates embedding using the loaded foundation model.

    Args:
        image_path: Either a path to an image file (str) or raw image bytes (bytes)

    Returns:
        A NumPy array representing the embedding, or None on error
    """
    global foundation_model  # Add explicit global declaration
    # Debug checkpoint
    print(f"DEBUG - In ml_models.get_foundation_model_embedding, foundation_model is: {'None' if foundation_model is None else 'Defined'}")
    print(f"DEBUG - foundation_model type: {type(foundation_model).__name__ if foundation_model else 'None'}")
    print(f"DEBUG - foundation_model id: {id(foundation_model) if foundation_model else 'None'}")
    
    # Ensure foundation model is loaded
    if foundation_model is None:
        logger.info("Foundation model not loaded, attempting to load from Hugging Face...")
        foundation_model = get_foundation_model()
    
    if foundation_model is None:
        logger.error("Foundation model could not be loaded. Cannot generate embedding.")
        return None
    try:
        # Get the image data as bytes
        if isinstance(image_path, str):
            # If path is provided, load the image from file
            print(f"DEBUG - Loading image from path: {image_path}")
            with open(image_path, 'rb') as f:
                image_bytes = f.read()
        else:
            # If bytes are provided, use directly
            print(f"DEBUG - Using provided image bytes. Length: {len(image_path)}")
            image_bytes = image_path
            
        # Import the necessary preprocessing functions
        from image_processing import preprocess_image_for_foundation, create_tf_example
            
        # 1. Preprocess the image (resize, RGB, PNG encode)
        processed_bytes = preprocess_image_for_foundation(image_bytes)
        if processed_bytes is None:
            print("Image preprocessing failed.")
            return None

        # 2. Create tf.Example proto
        input_tensor_proto = create_tf_example(processed_bytes)
        if input_tensor_proto is None:
            print("Failed to create tf.Example proto.")
            return None
            
        # 3. Run inference (model expects a batch, so wrap in a list/tf.constant)
        print("Running foundation model inference via TFSMLayer...")
        # Use optimized inference settings (threading configured at startup)
        with tf.device('/CPU:0'):  # Force CPU to avoid GPU overhead
            # The TFSMLayer handles the signature call implicitly
            output = foundation_model(inputs=tf.constant([input_tensor_proto]))
        
        # 4. Extract the embedding vector
        # Output is likely still a dictionary with the endpoint output name
        embedding_vector = output['embedding'].numpy()
        
        # 5. Ensure it's flattened to the expected shape
        embedding_flat = embedding_vector.flatten()
        print(f"Generated embedding vector with shape: {embedding_flat.shape}")
        
        return embedding_flat
    except Exception as e:
        logger.exception(f"Error generating foundation model embedding: {e}")
        import traceback
        traceback.print_exc()
        return None

# --- Initial Loading Call (Optional - can be done in main.py startup) ---
# load_classifier_and_encoder()
# load_foundation_model_from_hf() 
def predict_combined_conditions_full(embedding: np.ndarray, threshold: float = 0.5) -> Dict[str, float]:
    """Predicts skin conditions using the loaded full combined classifier and encoder, 
       returning a dictionary of condition names to probabilities above the threshold."""
    
    if combined_classifier_full is None or combined_encoder_full is None:
        logger.error("Full combined classifier or encoder not loaded. Cannot predict.")
        return {} # Return empty dict

    if not isinstance(embedding, np.ndarray) or embedding.ndim != 2:
        logger.error(f"Invalid input embedding shape: {embedding.shape}. Expected 2D array.")
        if embedding.ndim == 1:
            try:
                embedding = embedding.reshape(1, -1)
                logger.warning("Input embedding was 1D, reshaped to 2D.")
            except ValueError as reshape_err:
                 logger.error(f"Could not reshape 1D embedding: {reshape_err}")
                 return {}
        else:
            return {}

    try:
        logger.info(f"Predicting probabilities with combined_full model on embedding shape {embedding.shape}")
        # Predict probabilities using the OneVsRestClassifier
        # Output is a list of probability arrays per sample. We assume one sample.
        # For binary classifiers in OneVsRest, each array is [prob_neg, prob_pos]
        # For multi-class base estimators, it would be [prob_c1, prob_c2, ...]
        # Since our base is LogReg (binary for OvR), we expect shape (n_samples, n_classes, 2) if predict_proba is applied directly to base estimators
        # OR shape (n_samples, n_classes) if predict_proba is on the OvR wrapper directly (returning P(class=1))
        
        # Let's assume predict_proba on OvR returns P(class=1) directly for each class.
        # Shape should be (n_samples, n_classes)
        probabilities_matrix = combined_classifier_full.predict_proba(embedding)
        logger.info(f"Raw probability matrix shape: {probabilities_matrix.shape}")

        # Check if prediction is empty (e.g., if input was bad)
        if probabilities_matrix.size == 0 or probabilities_matrix.shape[0] == 0:
            logger.warning("Prediction resulted in empty probability matrix.")
            return {}
        
        # Assuming single sample input, probabilities is the first row
        probabilities = probabilities_matrix[0]
        
        # Get the class names corresponding to the probabilities from the encoder
        # Ensure the number of probabilities matches the number of classes in the encoder
        if len(probabilities) != len(combined_encoder_full.classes_):
            logger.error(f"Mismatch between probability count ({len(probabilities)}) and encoder class count ({len(combined_encoder_full.classes_)}). Cannot map results.")
            return {}
        
        class_names = combined_encoder_full.classes_
        
        # Create dictionary of results above threshold
        results: Dict[str, float] = {}
        for i, prob in enumerate(probabilities):
            if prob >= threshold: # Use >= threshold
                condition_name = class_names[i]
                results[condition_name] = round(float(prob), 3) # Store probability rounded
                logger.debug(f"Condition '{condition_name}' probability {prob:.3f} >= threshold {threshold}")
        
        logger.info(f"Predicted conditions above threshold ({threshold}): {list(results.keys())}")
        return results

    except AttributeError as ae:
        logger.error(f"AttributeError during prediction. Does the model support 'predict_proba'? Error: {ae}")
        return {}
    except ValueError as ve:
        logger.error(f"ValueError during prediction (e.g., shape mismatch?): {ve}")
        return {}
    except Exception as e:
        logger.exception(f"An unexpected error occurred during combined_full probability prediction: {e}")
        return {} 