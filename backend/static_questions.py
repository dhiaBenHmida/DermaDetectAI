# Static Questions Module
# Curated essential questions to be asked BEFORE image capture
# Extracted from existing adaptive_questions.py and enhanced_question_flow.py

from typing import List, Dict, Any
from pre_analysis_schemas import StaticQuestion

class StaticQuestionsManager:
    """
    Manages the core static questions asked before image capture.
    
    COMPREHENSIVE APPROACH (Client Requested):
    - 17 comprehensive questions covering all medical categories
    - Estimated completion time: 5-8 minutes
    - Covers: Demographics, Location, Morphology, Symptoms, History, Environment
    """
    
    @staticmethod
    def get_essential_static_questions() -> List[StaticQuestion]:
        """
        Returns the comprehensive list of questions to ask before image capture.
        CLIENT REQUESTED: All categories covered comprehensively.
        17 questions taking ~5-8 minutes to complete.
        """
        
        return [
            # 1. AGE - Critical for treatment safety
            StaticQuestion(
                question_id="age_range",
                question_text="What's your age range?",
                options=["Under 18", "18-30", "31-45", "46-60", "Over 60"],
                is_mandatory=True,
                allow_multiple_selection=False,
                rationale="Age affects treatment safety, dosing recommendations, and typical skin conditions"
            ),
            
            # 2. GENDER - Medically relevant for hormonal conditions
            StaticQuestion(
                question_id="gender",
                question_text="What is your gender?",
                options=[
                    "Male",
                    "Female", 
                    "Prefer not to say"
                ],
                is_mandatory=True,
                allow_multiple_selection=False,
                rationale="Gender affects hormonal skin conditions, treatment considerations, and typical condition patterns"
            ),

            # 3. PREGNANCY STATUS - Critical for treatment safety
            StaticQuestion(
                question_id="pregnancy_status",
                question_text="Are you currently pregnant, planning pregnancy, or breastfeeding?",
                options=[
                    "No", 
                    "Pregnant",
                    "Planning pregnancy", 
                    "Breastfeeding",
                    "Prefer not to say"
                ],
                is_mandatory=True,
                allow_multiple_selection=False,
                rationale="Many skin treatments are contraindicated during pregnancy and breastfeeding"
            ),
            
            # 4. DRUG ALLERGIES - Critical for safety
            StaticQuestion(
                question_id="drug_allergies",
                question_text="Do you have any known allergies to medications?",
                options=[
                    "No known drug allergies",
                    "Penicillin/Antibiotics", 
                    "Topical steroids",
                    "Retinoids (tretinoin, adapalene)",
                    "Benzoyl peroxide or salicylic acid",
                    "Other medications",
                    "Multiple allergies"
                ],
                is_mandatory=True,
                allow_multiple_selection=True,
                allow_other_option=True,
                other_placeholder="Please specify which medications...",
                rationale="Critical for safe treatment recommendations and preventing adverse reactions"
            ),
            
            # 5. SKIN SENSITIVITIES - Important for product recommendations
            StaticQuestion(
                question_id="skin_sensitivities",
                question_text="Do you have sensitive skin or known contact allergies?",
                options=[
                    "No known sensitivities",
                    "Fragrances",
                    "Preservatives", 
                    "Metals (nickel, etc.)",
                    "Cosmetic ingredients",
                    "Natural/essential oils",
                    "Multiple sensitivities"
                ],
                is_mandatory=False,
                allow_multiple_selection=True,
                allow_other_option=True,
                other_placeholder="Please specify substances...",
                rationale="Prevents adverse reactions to recommended skincare products"
            ),
            
            # 6. CURRENT MEDICATIONS - Drug interactions and skin effects
            StaticQuestion(
                question_id="current_medications",
                question_text="Are you currently taking any medications that might affect your skin?",
                options=[
                    "No medications",
                    "Birth control pills",
                    "Acne medications",
                    "Steroids (oral/topical)",
                    "Blood thinners", 
                    "Hormonal medications",
                    "Other prescription drugs"
                ],
                is_mandatory=False,
                allow_multiple_selection=True,
                allow_other_option=True,
                other_placeholder="Please specify medications...",
                rationale="Current medications can affect skin conditions and interact with treatments"
            ),
            
            # 7. FAMILY HISTORY - Genetic predisposition
            StaticQuestion(
                question_id="family_history",
                question_text="Do you or your family have a history of skin conditions?",
                options=[
                    "No family history",
                    "Acne",
                    "Eczema/Atopic dermatitis",
                    "Psoriasis",
                    "Allergic dermatitis",
                    "Skin cancer",
                    "Other skin conditions"
                ],
                is_mandatory=False,
                allow_multiple_selection=True,
                allow_other_option=True,
                other_placeholder="Please specify condition...",
                rationale="Family history indicates genetic predisposition to certain conditions"
            ),
            
            # 8. PREVIOUS DERMATOLOGIST - Medical history
            StaticQuestion(
                question_id="previous_dermatologist",
                question_text="Have you already seen a dermatologist for this issue?",
                options=[
                    "No, never seen a dermatologist",
                    "Yes, but no specific diagnosis given",
                    "Yes, diagnosed with acne",
                    "Yes, diagnosed with eczema/dermatitis", 
                    "Yes, diagnosed with rosacea",
                    "Yes, diagnosed with psoriasis",
                    "Yes, other diagnosis"
                ],
                is_mandatory=False,
                allow_multiple_selection=False,
                allow_other_option=True,
                other_placeholder="Please specify diagnosis...",
                rationale="Previous professional diagnosis provides important medical context"
            ),

            # 9. PRIMARY LOCATION - Essential for condition assessment
            StaticQuestion(
                question_id="primary_location",
                question_text="Where is your main skin concern located?",
                options=[
                    "Face",
                    "Scalp", 
                    "Neck",
                    "Chest/Back",
                    "Arms/Hands",
                    "Legs/Feet",
                    "Multiple areas",
                    "Other area"
                ],
                is_mandatory=True,
                allow_multiple_selection=False,
                allow_other_option=True,
                other_placeholder="Please specify location...",
                rationale="Location helps narrow differential diagnosis and guides appropriate imaging recommendations"
            ),
            
            # 10. NUMBER OF AFFECTED AREAS - Spread assessment
            StaticQuestion(
                question_id="affected_areas",
                question_text="How many areas are affected?",
                options=[
                    "One area only",
                    "Several areas", 
                    "Whole body/widespread"
                ],
                is_mandatory=True,
                allow_multiple_selection=False,
                rationale="Helps distinguish localized vs systemic conditions"
            ),

            # 11. DURATION - Key diagnostic indicator
            StaticQuestion(
                question_id="symptom_duration",
                question_text="How long have you been experiencing your current skin concerns?",
                options=[
                    "Less than 1 month",
                    "1-3 months", 
                    "3-6 months",
                    "6-12 months",
                    "Over 1 year",
                    "Comes and goes over time"
                ],
                is_mandatory=True,
                allow_multiple_selection=False,
                rationale="Duration helps differentiate between acute and chronic conditions and guides treatment urgency"
            ),
            
            # 12. SYMPTOM EVOLUTION - Diagnostic pattern
            StaticQuestion(
                question_id="symptom_evolution", 
                question_text="How have your skin symptoms changed over time?",
                options=[
                    "Getting worse rapidly",
                    "Getting worse gradually", 
                    "Staying about the same",
                    "Getting better slowly",
                    "Fluctuating - better and worse periods",
                    "Recently appeared/new symptoms"
                ],
                is_mandatory=True,
                allow_multiple_selection=False,
                rationale="Symptom evolution helps distinguish between progressive, stable, and episodic conditions"
            ),
            
            # 13. LESION APPEARANCE - Basic morphology
            StaticQuestion(
                question_id="lesion_appearance",
                question_text="What does the lesion look like?",
                options=[
                    "Pimple/Bump",
                    "Flat spot/Patch", 
                    "Redness/Inflammation",
                    "Flaky/Scaly skin",
                    "Raised plaque",
                    "Fluid-filled/Pustule",
                    "Crust/Scab",
                    "Multiple types"
                ],
                is_mandatory=True,
                allow_multiple_selection=True,
                rationale="Basic morphology guides differential diagnosis before image analysis"
            ),
            
            # 14. ASSOCIATED SYMPTOMS - Key symptoms
            StaticQuestion(
                question_id="associated_symptoms",
                question_text="Do you experience any of the following symptoms?",
                options=[
                    "None of these",
                    "Itching",
                    "Pain",
                    "Burning sensation",
                    "Bleeding",
                    "Oozing/Discharge"
                ],
                is_mandatory=True,
                allow_multiple_selection=True,
                rationale="Symptoms help distinguish inflammatory vs infectious vs malignant conditions"
            ),

            # 15. SUN EXPOSURE - Environmental factor
            StaticQuestion(
                question_id="sun_exposure",
                question_text="Are you regularly exposed to the sun?",
                options=[
                    "Rarely exposed to sun",
                    "Regular sun exposure with protection (sunscreen)",
                    "Regular sun exposure without protection",
                    "Frequent tanning/sunbathing",
                    "Outdoor work/sports"
                ],
                is_mandatory=False,
                allow_multiple_selection=False,
                rationale="Sun exposure is critical for photodamage, melasma, and skin cancer risk assessment"
            ),
            
            # 16. TRIGGERS - Environmental/lifestyle
            StaticQuestion(
                question_id="known_triggers",
                question_text="Have you noticed any triggers that make it worse?",
                options=[
                    "No obvious triggers",
                    "Stress",
                    "Certain foods",
                    "Sun exposure",
                    "Heat or cold",
                    "Cosmetics/skincare products",
                    "Medications",
                    "Hormonal changes"
                ],
                is_mandatory=False,
                allow_multiple_selection=True,
                rationale="Trigger identification helps with condition management and avoidance strategies"
            ),

            # 17. PREVIOUS TREATMENTS - Avoid ineffective approaches
            StaticQuestion(
                question_id="previous_treatments",
                question_text="What treatments have you tried for your skin concerns?",
                options=[
                    "No previous treatments",
                    "Over-the-counter creams/lotions",
                    "Prescription topical medications",
                    "Oral medications", 
                    "Professional procedures (facials, peels)",
                    "Home remedies/natural treatments",
                    "Multiple treatments"
                ],
                is_mandatory=False,
                allow_multiple_selection=True,
                allow_other_option=True,
                other_placeholder="Please specify treatments...",
                rationale="Treatment history helps avoid ineffective approaches and guides treatment intensity"
            )
        ]
    
    @staticmethod
    def get_questions_summary() -> Dict[str, Any]:
        """Returns summary information about the static questions"""
        questions = StaticQuestionsManager.get_essential_static_questions()
        
        mandatory_count = sum(1 for q in questions if q.is_mandatory)
        optional_count = len(questions) - mandatory_count
        
        return {
            "total_questions": len(questions),
            "mandatory_questions": mandatory_count,
            "optional_questions": optional_count,
            "estimated_time_minutes": 6,
            "categories": {
                "demographics": ["age_range", "gender"],
                "location_and_extent": ["primary_location", "affected_areas"],
                "morphology_and_symptoms": ["lesion_appearance", "associated_symptoms"],
                "medical_history": ["symptom_duration", "symptom_evolution", "family_history", "previous_dermatologist"],
                "safety": ["drug_allergies", "skin_sensitivities", "pregnancy_status"],
                "treatments": ["previous_treatments", "current_medications"],
                "environmental": ["sun_exposure", "known_triggers"]
            }
        }
    
    @staticmethod
    def validate_answers(answers: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Validates that all mandatory questions are answered
        Returns validation result with any missing mandatory questions
        """
        questions = StaticQuestionsManager.get_essential_static_questions()
        mandatory_questions = {q.question_id for q in questions if q.is_mandatory}
        
        answered_questions = {answer.get("question_id") for answer in answers}
        missing_mandatory = mandatory_questions - answered_questions
        
        return {
            "is_valid": len(missing_mandatory) == 0,
            "missing_mandatory": list(missing_mandatory),
            "total_answered": len(answered_questions),
            "completion_percentage": (len(answered_questions) / len(questions)) * 100
        }
