import io
import numpy as np
from PIL import Image
from typing import Optional
import base64
import tensorflow as tf # Needed for tf.train.Example, though might move Example creation later

def decode_base64_image(base64_string: str) -> Optional[bytes]:
    """Decodes a base64 encoded image string into bytes."""
    try:
        # Ensure correct padding
        missing_padding = len(base64_string) % 4
        if missing_padding:
            base64_string += '=' * (4 - missing_padding)
        image_data = base64.b64decode(base64_string)
        return image_data
    except base64.binascii.Error as e:
        print(f"Error decoding base64 image: {e}. String length: {len(base64_string)}")
        return None
    except Exception as e:
        print(f"Unexpected error decoding base64 image: {e}")
        return None

def preprocess_image_for_facemesh(image_bytes: bytes) -> Optional[np.ndarray]:
    """Converts image bytes into a NumPy array suitable for Mediapipe FaceMesh.

    Args:
        image_bytes: Raw bytes of the image file (e.g., from reading a file or decoded base64).

    Returns:
        A NumPy array representing the image in RGB format, or None if processing fails.
    """
    if not image_bytes:
        print("Error: No image bytes provided for preprocessing.")
        return None
    try:
        # Open image using Pillow
        pil_image = Image.open(io.BytesIO(image_bytes))

        # Ensure image is in RGB format (Mediapipe expects RGB)
        if pil_image.mode != 'RGB':
            pil_image = pil_image.convert('RGB')
            print("Image converted to RGB format.")

        # Convert PIL image to NumPy array
        image_np = np.array(pil_image)
        print(f"Image preprocessed successfully. Shape: {image_np.shape}")
        return image_np
    except Image.UnidentifiedImageError:
        print("Error: Cannot identify image file. It might be corrupted or in an unsupported format.")
        return None
    except Exception as e:
        print(f"Error preprocessing image for facemesh: {e}")
        return None

def preprocess_image_for_foundation(image_bytes: bytes, target_size: int = 448) -> Optional[bytes]:
    """Preprocesses image bytes for the Derm Foundation model.
    
    Resizes to target_size, converts to RGB, and encodes as PNG bytes.
    Normalization is NOT currently applied here, assuming the model handles it or 
    it's incorporated into the tf.Example structure/model graph.
    Args:
        image_bytes: Raw bytes of the image.
        target_size: The edge dimension for resizing (default 448).
    Returns:
        Processed image bytes (PNG format), or None on error.
    """
    if not image_bytes:
        print("Error: No image bytes provided for foundation model preprocessing.")
        return None
    try:
        img = Image.open(io.BytesIO(image_bytes))
        
        # Resize the image using fastest method
        img_resized = img.resize((target_size, target_size), Image.Resampling.NEAREST)
        
        # Convert to RGB
        img_rgb = img_resized.convert('RGB')
        
        # Re-encode as PNG bytes
        buf = io.BytesIO()
        img_rgb.save(buf, format='PNG')
        processed_image_bytes = buf.getvalue()
        
        print(f"Image preprocessed for Foundation Model: Resized to {target_size}x{target_size}, RGB, PNG encoded.")
        return processed_image_bytes
        
    except Exception as e:
        print(f"Error preprocessing image for foundation model: {e}")
        return None

def create_tf_example(image_bytes: bytes) -> Optional[bytes]:
    """Creates a serialized tf.train.Example proto containing the image bytes."""
    if not image_bytes:
        return None
    try:
        feature = {
            'image/encoded': tf.train.Feature(bytes_list=tf.train.BytesList(value=[image_bytes]))
        }
        example = tf.train.Example(features=tf.train.Features(feature=feature))
        return example.SerializeToString()
    except Exception as e:
        print(f"Error creating tf.Example: {e}")
        return None

# Example: Add function to encode numpy array back to base64 if needed
def encode_image_to_base64(image_np: np.ndarray, format: str = 'JPEG') -> Optional[str]:
    """Encodes a NumPy image array back to a base64 string."""
    try:
        pil_image = Image.fromarray(image_np)
        buffer = io.BytesIO()
        pil_image.save(buffer, format=format)
        img_str = base64.b64encode(buffer.getvalue()).decode('utf-8')
        return img_str
    except Exception as e:
        print(f"Error encoding image to base64: {e}")
        return None 