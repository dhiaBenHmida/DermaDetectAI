import numpy as np
from typing import List, Optional
import tensorflow as tf

# Import the loaded Foundation Model - Simplified
from ml_models import foundation_model, face_mesh, get_foundation_model_embedding as ml_get_foundation_model_embedding
# Import preprocessing and tf.Example creation functions - Simplified
from image_processing import preprocess_image_for_foundation, create_tf_example
# Import schema needed for restored function - Simplified
from schemas import FaceMeshPoint 

# Function replaced with proxy to ml_models implementation
def get_foundation_model_embedding(image_bytes: bytes) -> Optional[np.ndarray]:
    """Wrapper for ml_models.get_foundation_model_embedding."""
    print("DEBUG - feature_extraction.get_foundation_model_embedding called, delegating to ml_models")
    return ml_get_foundation_model_embedding(image_bytes)

def prepare_embedding_for_classifier(embedding: Optional[np.ndarray]) -> Optional[np.ndarray]:
    """Prepares the raw embedding vector for the classifier.
    
    Currently reshapes from (6144,) to (1, 6144).
    Args:
        embedding: The flat embedding vector (shape 6144,).
    Returns:
        Reshaped embedding (shape 1, 6144) or None.
    """
    if embedding is None:
        print("Cannot prepare None embedding for classifier.")
        return None
        
    if embedding.shape != (6144,):
        print(f"Warning: Input embedding has shape {embedding.shape}, expected (6144,). Cannot reshape reliably.")
        # Handle incorrect shape - perhaps return None or try reshaping anyway if confident?
        # For now, let's return None to prevent downstream errors.
        return None
        
    try:
        # Reshape to (1, n_features) as expected by sklearn classifiers
        classifier_input = embedding.reshape(1, -1)
        print(f"Reshaped embedding for classifier. Shape: {classifier_input.shape}")
        return classifier_input
    except Exception as e:
        print(f"Error reshaping embedding: {e}")
        return None

# --- Restored MediaPipe Face Mesh Extraction --- 
# This is kept *only* for face detection and potentially visualization landmarks,
# *not* for classifier features.
def extract_features_with_facemesh(image_np: np.ndarray) -> Optional[List[FaceMeshPoint]]:
    """Extracts face mesh landmarks using the pre-loaded Mediapipe FaceMesh model."""
    if face_mesh is None:
        print("FaceMesh model not loaded/initialized. Cannot extract mesh features.")
        return None
    if image_np is None or image_np.size == 0:
        print("Error: Invalid image array provided for mesh feature extraction.")
        return None

    try:
        results = face_mesh.process(image_np)
        if not results.multi_face_landmarks:
            # This is not an error, just means no face was found
            print("No face detected by Mediapipe Face Mesh.")
            return None

        face_landmarks = results.multi_face_landmarks[0]
        mesh_points: List[FaceMeshPoint] = []
        for landmark in face_landmarks.landmark:
            mesh_points.append(FaceMeshPoint(x=landmark.x, y=landmark.y, z=landmark.z))

        print(f"Face mesh landmarks extracted successfully ({len(mesh_points)} points).")
        return mesh_points

    except Exception as e:
        print(f"Error extracting features with FaceMesh: {e}")
        return None

# --- Removed Unused Geometric Features Function --- 
# def calculate_geometric_features(...): ...