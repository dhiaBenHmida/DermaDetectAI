import numpy as np
import cv2
from typing import Dict, List, Tuple, Optional, Any
from PIL import Image
import io
from sklearn.cluster import KMeans
import colorsys

# Fitzpatrick scale definitions with scientific measurements
FITZPATRICK_SCALE = {
    'Type I': {
        'name': 'Type I',
        'description': 'Pale white skin, blue/green eyes, blonde/red hair',
        'color': '#FFEDE3',
        'ita_range': (55, 90),
        'lstar_range': (70, 80),
    },
    'Type II': {
        'name': 'Type II',
        'description': 'Fair skin, blue eyes',
        'color': '#FFDDC8',
        'ita_range': (41, 54),
        'lstar_range': (65, 70),
    },
    'Type III': {
        'name': 'Type III',
        'description': 'Darker white skin',
        'color': '#FFCDA7',
        'ita_range': (28, 40),
        'lstar_range': (60, 65),
    },
    'Type IV': {
        'name': 'Type IV',
        'description': 'Light brown skin',
        'color': '#FFB981',
        'ita_range': (10, 27),
        'lstar_range': (55, 60),
    },
    'Type V': {
        'name': 'Type V',
        'description': 'Brown skin',
        'color': '#C68642',
        'ita_range': (-30, 9),
        'lstar_range': (45, 55),
    },
    'Type VI': {
        'name': 'Type VI',
        'description': 'Dark brown or black skin',
        'color': '#603311',
        'ita_range': (-90, -31),
        'lstar_range': (30, 45),
    }
}

# PERLA Palette for alternative skin tone classification
PERLA_PALETTE = {
    'Pale': {
        'description': 'Very light skin tone',
        'color': '#FFECE3',
        'lstar_range': (75, 85),
    },
    'Etruscan': {
        'description': 'Light to medium skin tone',
        'color': '#FFD6B3',
        'lstar_range': (65, 75),
    },
    'Reddish': {
        'description': 'Medium skin tone with reddish undertone',
        'color': '#E8AD8C',
        'lstar_range': (55, 65),
    },
    'Light Brown': {
        'description': 'Medium to dark skin tone',
        'color': '#C68642',
        'lstar_range': (45, 55),
    },
    'Average Brown': {
        'description': 'Dark skin tone',
        'color': '#8D5524',
        'lstar_range': (35, 45),
    },
    'Dark': {
        'description': 'Very dark skin tone',
        'color': '#4F2C14',
        'lstar_range': (25, 35),
    }
}

def create_skin_mask(image_np: np.ndarray) -> np.ndarray:
    """
    Creates a binary mask of skin pixels in the image.
    
    Args:
        image_np: RGB image as numpy array
        
    Returns:
        Binary mask where skin pixels are 255 and non-skin pixels are 0
    """
    # Convert to HSV color space for better skin segmentation
    image_hsv = cv2.cvtColor(image_np, cv2.COLOR_RGB2HSV)
    
    # Define HSV range for skin detection
    # These ranges work for various skin tones but may need adjustment
    lower_threshold = np.array([0, 20, 70], dtype=np.uint8)
    upper_threshold = np.array([20, 150, 255], dtype=np.uint8)
    
    # Create mask for reddish/yellowish skin tones
    mask1 = cv2.inRange(image_hsv, lower_threshold, upper_threshold)
    
    # Additional range for darker skin tones
    lower_threshold2 = np.array([165, 20, 70], dtype=np.uint8)
    upper_threshold2 = np.array([180, 150, 255], dtype=np.uint8)
    mask2 = cv2.inRange(image_hsv, lower_threshold2, upper_threshold2)
    
    # Combine the masks
    skin_mask = cv2.bitwise_or(mask1, mask2)
    
    # Apply morphological operations to clean up the mask
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    skin_mask = cv2.morphologyEx(skin_mask, cv2.MORPH_OPEN, kernel)
    skin_mask = cv2.morphologyEx(skin_mask, cv2.MORPH_CLOSE, kernel)
    
    return skin_mask

def extract_skin_regions(image_np: np.ndarray, face_detected: bool = True) -> np.ndarray:
    """
    Extracts skin regions from the image.
    
    Args:
        image_np: RGB image as numpy array
        face_detected: Whether a face was detected in the image
        
    Returns:
        Numpy array containing only skin pixels (non-skin pixels are set to black)
    """
    # Create a skin mask
    skin_mask = create_skin_mask(image_np)
    
    # If a face was detected, focus on the central area to reduce false positives
    if face_detected:
        # Create a center-weighted mask to focus on face area
        height, width = skin_mask.shape
        center_x, center_y = width // 2, height // 2
        
        # Create a radial gradient mask (higher weight in center)
        y, x = np.ogrid[:height, :width]
        # Create normalized distance from center (0 to 1)
        distance = np.sqrt((x - center_x)**2 + (y - center_y)**2) / (np.sqrt(width**2 + height**2) / 2)
        # Create center weight mask (1 at center, 0 at edges)
        center_weight = np.clip(1 - distance, 0, 1)
        
        # Convert to uint8 for multiplication with skin mask
        center_weight = (center_weight * 255).astype(np.uint8)
        
        # Weight the skin mask to prefer central regions
        skin_mask = cv2.multiply(skin_mask, center_weight, scale=1/255)
    
    # Apply the mask to the original image
    skin_only = cv2.bitwise_and(image_np, image_np, mask=skin_mask)
    
    return skin_only

def detect_dominant_colors(skin_image: np.ndarray, n_colors: int = 3) -> List[Dict[str, Any]]:
    """
    Finds the dominant colors in the skin regions.
    
    Args:
        skin_image: Image with only skin pixels (non-skin pixels are black)
        n_colors: Number of dominant colors to extract
        
    Returns:
        List of dictionaries containing color information
    """
    # Reshape the image to be a list of pixels
    pixels = skin_image.reshape(-1, 3)
    
    # Filter out black pixels (non-skin pixels)
    mask = np.all(pixels > 5, axis=1)  # Use 5 instead of 0 to account for noise
    skin_pixels = pixels[mask]
    
    # If no skin pixels are found, return empty list
    if len(skin_pixels) == 0:
        return []
    
    # If there are too few pixels, reduce the number of clusters
    if len(skin_pixels) < n_colors * 10:
        n_colors = max(1, len(skin_pixels) // 10)
    
    # Apply K-means clustering
    kmeans = KMeans(n_clusters=n_colors, random_state=42, n_init=10)
    kmeans.fit(skin_pixels)
    
    # Get the colors and their percentages
    colors = kmeans.cluster_centers_.astype(int)
    
    # Count pixels in each cluster
    labels = kmeans.labels_
    counts = np.bincount(labels)
    percentages = counts / len(labels)
    
    # Sort by percentage (most common first)
    indices = np.argsort(-percentages)
    
    # Create result list
    result = []
    for i in indices:
        color_rgb = colors[i]
        hex_color = '#{:02x}{:02x}{:02x}'.format(color_rgb[0], color_rgb[1], color_rgb[2])
        result.append({
            'color': hex_color,
            'percent': f"{percentages[i]:.2f}"
        })
    
    return result

def rgb_to_lab(r: int, g: int, b: int) -> Tuple[float, float, float]:
    """
    Convert RGB color to CIE L*a*b* color space.
    
    Args:
        r, g, b: RGB color values (0-255)
        
    Returns:
        L*, a*, b* values
    """
    # Normalize RGB values
    r, g, b = r/255.0, g/255.0, b/255.0
    
    # Convert to XYZ
    r = ((r + 0.055) / 1.055) ** 2.4 if r > 0.04045 else r / 12.92
    g = ((g + 0.055) / 1.055) ** 2.4 if g > 0.04045 else g / 12.92
    b = ((b + 0.055) / 1.055) ** 2.4 if b > 0.04045 else b / 12.92
    
    x = r * 0.4124 + g * 0.3576 + b * 0.1805
    y = r * 0.2126 + g * 0.7152 + b * 0.0722
    z = r * 0.0193 + g * 0.1192 + b * 0.9505
    
    # Normalize for D65 white point
    x = x / 0.95047
    y = y / 1.00000
    z = z / 1.08883
    
    # Convert XYZ to Lab
    x = x ** (1/3) if x > 0.008856 else 7.787 * x + 16/116
    y = y ** (1/3) if y > 0.008856 else 7.787 * y + 16/116
    z = z ** (1/3) if z > 0.008856 else 7.787 * z + 16/116
    
    L = (116 * y) - 16
    a = 500 * (x - y)
    b = 200 * (y - z)
    
    return L, a, b

def calculate_ita(L: float, b: float) -> float:
    """
    Calculate Individual Typology Angle (ITA) from L* and b* values.
    
    Args:
        L: L* value from Lab color space
        b: b* value from Lab color space
        
    Returns:
        ITA value in degrees
    """
    return (np.arctan((L - 50) / b) * 180 / np.pi) if b != 0 else 0

def get_fitzpatrick_type(ita_value: float) -> str:
    """
    Determine Fitzpatrick skin type based on ITA value.
    
    Args:
        ita_value: Individual Typology Angle
        
    Returns:
        Fitzpatrick skin type (I-VI)
    """
    for type_name, type_info in FITZPATRICK_SCALE.items():
        min_ita, max_ita = type_info['ita_range']
        if min_ita <= ita_value <= max_ita:
            return type_name
    
    # Default fallback based on ITA ranges
    if ita_value > 55:
        return 'Type I'
    elif ita_value > 40:
        return 'Type II'
    elif ita_value > 27:
        return 'Type III'
    elif ita_value > 9:
        return 'Type IV'
    elif ita_value > -31:
        return 'Type V'
    else:
        return 'Type VI'

def get_perla_type(L: float) -> str:
    """
    Determine PERLA skin type based on L* value.
    
    Args:
        L: L* value from Lab color space
        
    Returns:
        PERLA skin type (Pale, Etruscan, Reddish, Light Brown, Average Brown, Dark)
    """
    for type_name, type_info in PERLA_PALETTE.items():
        min_L, max_L = type_info['lstar_range']
        if min_L <= L <= max_L:
            return type_name
    
    # Default fallback based on L* value
    if L > 75:
        return 'Pale'
    elif L > 65:
        return 'Etruscan'
    elif L > 55:
        return 'Reddish'
    elif L > 45:
        return 'Light Brown'
    elif L > 35:
        return 'Average Brown'
    else:
        return 'Dark'

def analyze_skin_tone(image_np: np.ndarray, face_detected: bool = True) -> Dict[str, Any]:
    """
    Analyzes the skin tone of an image.
    
    Args:
        image_np: RGB image as numpy array
        face_detected: Whether a face was detected in the image
        
    Returns:
        Dictionary with skin tone analysis results
    """
    # Extract skin regions
    skin_regions = extract_skin_regions(image_np, face_detected)
    
    # Get dominant colors
    dominant_colors = detect_dominant_colors(skin_regions)
    
    if not dominant_colors:
        return {
            "dominant_colors": [],
            "skin_tone": None,
            "fitzpatrick_type": None,
            "perla_type": None,
            "ita_value": None,
            "l_value": None,
            "accuracy": 0
        }
    
    # Use the most dominant color for skin tone analysis
    main_color_hex = dominant_colors[0]['color']
    # Convert hex to RGB
    r = int(main_color_hex[1:3], 16)
    g = int(main_color_hex[3:5], 16)
    b = int(main_color_hex[5:7], 16)
    
    # Convert to Lab color space
    L, a, b_value = rgb_to_lab(r, g, b)
    
    # Calculate ITA value
    ita_value = calculate_ita(L, b_value)
    
    # Determine Fitzpatrick type
    fitzpatrick_type = get_fitzpatrick_type(ita_value)
    
    # Determine PERLA type
    perla_type = get_perla_type(L)
    
    # Calculate accuracy based on clustering quality
    # More homogeneous skin color suggests higher accuracy
    if len(dominant_colors) > 1:
        percent_main = float(dominant_colors[0]['percent'])
        accuracy = percent_main * 100  # Higher percentage of main color = higher accuracy
    else:
        accuracy = 85  # Default accuracy when only one color is detected
    
    result = {
        "dominant_colors": dominant_colors,
        "skin_tone": main_color_hex,
        "fitzpatrick_type": fitzpatrick_type,
        "perla_type": perla_type,
        "ita_value": round(ita_value, 2),
        "l_value": round(L, 2),
        "accuracy": round(accuracy, 2)
    }
    
    return result

def analyze_skin_tone_from_bytes(image_bytes: bytes, face_detected: bool = True) -> Dict[str, Any]:
    """
    Analyzes the skin tone from image bytes.
    
    Args:
        image_bytes: Raw image bytes
        face_detected: Whether a face was detected in the image
        
    Returns:
        Dictionary with skin tone analysis results
    """
    try:
        # Convert bytes to numpy array
        pil_image = Image.open(io.BytesIO(image_bytes))
        
        # Ensure image is in RGB format
        if pil_image.mode != 'RGB':
            pil_image = pil_image.convert('RGB')
        
        # Convert to numpy array
        image_np = np.array(pil_image)
        
        # Analyze skin tone
        return analyze_skin_tone(image_np, face_detected)
    except Exception as e:
        print(f"Error analyzing skin tone from bytes: {e}")
        return {
            "dominant_colors": [],
            "skin_tone": None,
            "fitzpatrick_type": None,
            "perla_type": None,
            "ita_value": None,
            "l_value": None,
            "accuracy": 0,
            "error": str(e)
        } 