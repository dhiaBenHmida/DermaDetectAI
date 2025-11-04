import random
import numpy as np
from typing import List, Dict, Any

# Import necessary schemas from the schemas module
# Adjust the import path if schemas.py is located differently relative to mock_data.py
from schemas import FaceMeshPoint, HeatmapData, RecommendedProduct

# --- Mock Data Constants --- 

# Detailed mock conditions data
SKIN_CONDITIONS: List[Dict[str, Any]] = [
    {
        "id": "acne_vulgaris",
        "name": "Acne Vulgaris",
        "probability": 0.85, # Example probability
        "description": "Inflammatory skin condition characterized by pimples, blackheads, and lesions, primarily affecting the face, chest, and back.",
        "recommendations": [
            "Use a gentle, non-comedogenic cleanser twice daily",
            "Apply benzoyl peroxide or salicylic acid spot treatments",
            "Avoid touching your face and picking at lesions",
            "Consider consulting a dermatologist for prescription treatments if severe"
        ],
        "severity": "medium", # Example severity based on probability
        "affectedAreas": [
            {"x": 0.4, "y": 0.3, "z": 0.02},
            {"x": 0.6, "y": 0.35, "z": 0.01},
            {"x": 0.55, "y": 0.4, "z": 0.015}
        ],
        "treatmentOptions": [
            {"name": "Benzoyl Peroxide", "type": "topical", "description": "Kills bacteria and reduces inflammation"},
            {"name": "Retinoids", "type": "prescription", "description": "Unclogs pores and reduces inflammation"},
            {"name": "Antibiotics", "type": "prescription", "description": "Controls bacterial infection and inflammation"}
        ],
        "medicalTerms": ["comedones", "papules", "pustules", "nodules", "cysts"]
    },
    {
        "id": "rosacea",
        "name": "Rosacea",
        "probability": 0.72,
        "description": "Chronic inflammatory skin condition causing facial redness, visible blood vessels, and sometimes small red bumps filled with pus.",
        "recommendations": [
            "Use gentle, fragrance-free skincare products",
            "Always apply broad-spectrum sunscreen (SPF 30+)",
            "Avoid known triggers like spicy foods, alcohol, and extreme temperatures",
            "Consider medical consultation for prescription treatments"
        ],
        "severity": "medium",
        "affectedAreas": [
            {"x": 0.45, "y": 0.32, "z": 0.01},
            {"x": 0.55, "y": 0.32, "z": 0.01},
            {"x": 0.5, "y": 0.38, "z": 0.02}
        ],
        "treatmentOptions": [
            {"name": "Azelaic Acid", "type": "topical", "description": "Reduces inflammation and redness"},
            {"name": "Metronidazole", "type": "topical", "description": "Antibiotic to reduce inflammation"},
            {"name": "Oral Antibiotics", "type": "prescription", "description": "For moderate to severe cases"}
        ],
        "medicalTerms": ["erythema", "telangiectasia", "papules", "pustules", "rhinophyma"]
    },
    {
        "id": "eczema",
        "name": "Eczema (Atopic Dermatitis)",
        "probability": 0.68,
        "description": "Chronic skin condition causing dry, itchy, and inflamed skin, often appearing in patches.",
        "recommendations": [
            "Moisturize frequently with fragrance-free creams or ointments",
            "Use gentle, soap-free cleansers",
            "Identify and avoid triggers (certain fabrics, detergents, foods)",
            "Apply cool compresses to itchy areas"
        ],
        "severity": "medium",
        "affectedAreas": [
            {"x": 0.3, "y": 0.4, "z": 0.015},
            {"x": 0.7, "y": 0.4, "z": 0.015},
            {"x": 0.5, "y": 0.45, "z": 0.01}
        ],
        "treatmentOptions": [
            {"name": "Topical Corticosteroids", "type": "prescription", "description": "Reduces inflammation and itching"},
            {"name": "Calcineurin Inhibitors", "type": "prescription", "description": "Reduces inflammation without steroid side effects"},
            {"name": "Moisturizers", "type": "over-the-counter", "description": "Maintains skin hydration"}
        ],
        "medicalTerms": ["xerosis", "lichenification", "pruritus", "excoriation", "vesicles"]
    },
        {
        "id": "psoriasis",
        "name": "Psoriasis",
        "probability": 0.65,
        "description": "Chronic autoimmune condition causing rapid skin cell turnover, resulting in thick, red patches with silvery scales.",
        "recommendations": [
            "Keep skin moisturized to reduce scaling",
            "Get brief, daily exposure to sunlight (under medical guidance)",
            "Avoid skin injuries, infections, and stress when possible",
            "Consider medically-supervised treatments for persistent cases"
        ],
        "severity": "high",
        "affectedAreas": [
            {"x": 0.35, "y": 0.45, "z": 0.02},
            {"x": 0.65, "y": 0.45, "z": 0.02}
        ],
        "treatmentOptions": [
            {"name": "Topical Steroids", "type": "prescription", "description": "Reduces inflammation and slows skin cell growth"},
            {"name": "Biologics", "type": "prescription", "description": "Targets specific parts of the immune system"},
            {"name": "Phototherapy", "type": "medical procedure", "description": "Controlled exposure to UVB light"}
        ],
        "medicalTerms": ["plaques", "erythema", "desquamation", "pustular", "guttate"]
    },
    {
        "id": "hyperpigmentation",
        "name": "Hyperpigmentation",
        "probability": 0.78,
        "description": "Darkened patches of skin caused by excess melanin production due to sun damage, inflammation, or hormonal changes.",
        "recommendations": [
            "Use broad-spectrum sunscreen daily (SPF 30+)",
            "Apply products with ingredients like vitamin C, niacinamide, or kojic acid",
            "Consider treatments with alpha hydroxy acids (AHAs) or retinoids",
            "Avoid picking at skin and protect from sun exposure"
        ],
        "severity": "low",
        "affectedAreas": [
            {"x": 0.45, "y": 0.25, "z": 0.005},
            {"x": 0.55, "y": 0.25, "z": 0.005}
        ],
        "treatmentOptions": [
            {"name": "Hydroquinone", "type": "prescription", "description": "Reduces melanin production"},
            {"name": "Vitamin C Serum", "type": "over-the-counter", "description": "Antioxidant that brightens skin"},
            {"name": "Chemical Peels", "type": "medical procedure", "description": "Removes outer skin layer to reduce pigmentation"}
        ],
        "medicalTerms": ["melasma", "post-inflammatory hyperpigmentation", "solar lentigines", "chloasma"]
    },
    {
        "id": "dryness",
        "name": "Skin Dryness",
        "probability": 0.82,
        "description": "Skin condition characterized by roughness, flaking, and a sensation of tightness due to insufficient moisture and natural oils.",
        "recommendations": [
            "Use a rich, fragrance-free moisturizer at least twice daily",
            "Take shorter showers with warm (not hot) water",
            "Use a humidifier in dry environments",
            "Drink adequate water and consume omega-3 fatty acids"
        ],
        "severity": "low",
        "affectedAreas": [
            {"x": 0.3, "y": 0.5, "z": 0.01},
            {"x": 0.7, "y": 0.5, "z": 0.01},
            {"x": 0.5, "y": 0.6, "z": 0.01}
        ],
        "treatmentOptions": [
            {"name": "Humectants", "type": "over-the-counter", "description": "Draws moisture into the skin (glycerin, hyaluronic acid)"},
            {"name": "Emollients", "type": "over-the-counter", "description": "Fills spaces between skin cells (ceramides, fatty acids)"},
            {"name": "Occlusives", "type": "over-the-counter", "description": "Creates a barrier to prevent moisture loss (petrolatum, oils)"}
        ],
        "medicalTerms": ["xerosis cutis", "asteatosis", "pruritus", "desquamation", "fissures"]
    }
]

# Mock product recommendations
RECOMMENDED_PRODUCTS: List[Dict[str, Any]] = [
    {
        "name": "Gentle Cleanser Pro",
        "price": 25.99,
        "description": "A mild cleanser suitable for sensitive skin.",
        "ingredients": ["Aqua", "Glycerin", "Sodium Laureth Sulfate"],
        "forConditions": ["acne_vulgaris", "rosacea", "eczema", "dryness"], # Expanded example
        "imageUrl": "https://via.placeholder.com/150/0000FF/808080?text=Cleanser"
    },
    {
        "name": "HydraBoost Moisturizer",
        "price": 35.50,
        "description": "Deeply hydrating moisturizer for dry and normal skin.",
        "ingredients": ["Hyaluronic Acid", "Ceramides", "Vitamin E"],
        "forConditions": ["eczema", "dryness", "psoriasis"],
        "imageUrl": "https://via.placeholder.com/150/FF0000/FFFFFF?text=Moisturizer"
    },
     {
        "name": "Acne Control Serum",
        "price": 42.00,
        "description": "Targeted serum with Salicylic Acid to fight acne.",
        "ingredients": ["Salicylic Acid", "Niacinamide", "Zinc PCA"],
        "forConditions": ["acne_vulgaris"],
        "imageUrl": "https://via.placeholder.com/150/00FF00/000000?text=Serum"
    },
    {
        "name": "Brightening Vitamin C Serum",
        "price": 48.00,
        "description": "Helps reduce hyperpigmentation and brightens skin tone.",
        "ingredients": ["Vitamin C (Ascorbic Acid)", "Ferulic Acid", "Vitamin E"],
        "forConditions": ["hyperpigmentation"],
        "imageUrl": "https://via.placeholder.com/150/FFA500/FFFFFF?text=Vit+C+Serum"
    },
    {
        "name": "Soothing Relief Cream",
        "price": 30.00,
        "description": "Calms redness and irritation associated with rosacea.",
        "ingredients": ["Azelaic Acid Derivative", "Centella Asiatica", "Oat Extract"],
        "forConditions": ["rosacea"],
        "imageUrl": "https://via.placeholder.com/150/FFC0CB/000000?text=Soothing+Cream"
    }
]

# Mock skin types and tones
SKIN_TYPES: List[str] = ["normal", "dry", "oily", "combination", "sensitive"]
SKIN_TONES: List[str] = ["very fair", "fair", "medium", "olive", "brown", "dark brown", "deep"]


# --- Mock Data Generation Functions --- 

def generate_realistic_face_mesh(num_points: int = 468) -> List[FaceMeshPoint]:
    """Generate a somewhat realistic-looking face mesh pattern using FaceMeshPoint schema."""
    points = []
    face_width = 0.4 + random.uniform(-0.05, 0.05) # Add slight variation
    face_height = 0.6 + random.uniform(-0.05, 0.05)
    face_center_x = 0.5 + random.uniform(-0.02, 0.02)
    face_center_y = 0.4 + random.uniform(-0.03, 0.03)
    
    for i in range(num_points):
        # Use parametric equations (like an ellipse) with noise for distribution
        t = (i / num_points) * 2 * np.pi
        noise_factor = 0.05 + random.random() * 0.1
        
        x_offset = np.cos(t) * face_width * (0.5 + noise_factor)
        y_offset = np.sin(t) * face_height * (0.5 + noise_factor * 1.2) # Slightly more vertical spread
        
        # Add Gaussian noise for jitter
        x = face_center_x + x_offset + np.random.normal(0, 0.015)
        y = face_center_y + y_offset + np.random.normal(0, 0.015)
        # Simulate some depth variation, smaller z for points near center
        z = (np.sqrt(x_offset**2 + y_offset**2) / max(face_width, face_height)) * 0.05 + random.uniform(-0.01, 0.01)
        
        # Clamp points to valid range [0, 1]
        x = max(0.0, min(1.0, x))
        y = max(0.0, min(1.0, y))
        z = max(-0.1, min(0.1, z)) # Allow slight negative z
        
        # Append using the imported FaceMeshPoint schema
        points.append(FaceMeshPoint(x=x, y=y, z=z))
        
    print(f"Generated mock face mesh with {len(points)} points.")
    return points

def generate_realistic_heatmap(face_mesh_points: List[FaceMeshPoint]) -> HeatmapData:
    """Generates mock heatmap data using HeatmapData schema."""
    if not face_mesh_points:
        print("No face mesh points provided for heatmap generation.")
        return HeatmapData(points=[], intensities=[])

    # Simulate intensity clustering in certain areas (e.g., forehead, cheeks)
    num_heatmap_points = min(len(face_mesh_points), 100) # Limit number of points for visualization
    heatmap_points_indices = random.sample(range(len(face_mesh_points)), k=num_heatmap_points)
    heatmap_points = [face_mesh_points[i] for i in heatmap_points_indices]
    
    intensities = []
    for p in heatmap_points:
        # Example: Higher intensity on forehead (y < 0.3) or cheeks (x < 0.4 or x > 0.6)
        base_intensity = random.uniform(0.1, 0.5)
        if p.y < 0.3 or p.x < 0.4 or p.x > 0.6:
            intensity = base_intensity + random.uniform(0.3, 0.5) # Boost intensity
        else:
            intensity = base_intensity
        intensities.append(min(1.0, intensity)) # Clamp intensity to max 1.0

    print(f"Generated mock heatmap data with {len(heatmap_points)} points.")
    # Return using the imported HeatmapData schema
    return HeatmapData(
        points=heatmap_points,
        intensities=intensities,
        colorMap=random.choice(["viridis", "plasma", "inferno", "magma"]) # Random colormap
    ) 