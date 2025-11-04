# Pre-Analysis Logic Module
# Handles the questions-first flow logic before image capture

import logging
import uuid
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime

# Import schemas and models
from pre_analysis_schemas import (
    StaticQuestion, StaticQuestionsResponse, StaticAnswer, StaticAnswersRequest,
    DiagnosticSession
)
from static_questions import StaticQuestionsManager
from session_storage_service import SessionStorageService
from database import get_db
from cache_service import cache_service # <-- IMPORT NEW SERVICE

# Import MedGemma for text-based initial diagnosis
# from medgemma_pipeline import run_medgemma_analysis # <-- MOVE

# REMOVED: In-memory session storage is now handled by the persistent Redis CacheService.
# _session_cache: Dict[str, DiagnosticSession] = {}
# _session_cache_lock = threading.RLock()

class PreAnalysisManager:
    """Manages the pre-image analysis flow using a persistent cache."""
    
    @staticmethod
    def get_static_questions() -> StaticQuestionsResponse:
        """
        Returns the curated static questions to be asked before image capture
        """
        try:
            questions = StaticQuestionsManager.get_essential_static_questions()
            summary = StaticQuestionsManager.get_questions_summary()
            
            return StaticQuestionsResponse(
                success=True,
                questions=questions,
                total_questions=summary["total_questions"],
                estimated_time_minutes=summary["estimated_time_minutes"],
                instructions="Please answer these questions to help us provide more accurate skin analysis. Your answers will help us focus on the most likely conditions and provide safer treatment recommendations."
            )
            
        except Exception as e:
            logging.error(f"Error getting static questions: {e}")
            return StaticQuestionsResponse(
                success=False,
                questions=[],
                total_questions=0,
                estimated_time_minutes=0,
                instructions="Error loading questions. Please try again."
            )
    
    @staticmethod
    def create_diagnostic_session(
        answers: List[StaticAnswer], #<-- Made non-optional
        user_id: Optional[str] = None,
        session_id: Optional[str] = None
    ) -> str:
        """
        Creates a new diagnostic session WITH answers. This is the single point of truth.
        """
        # Use provided session_id or generate new one
        if not session_id:
            session_id = str(uuid.uuid4())
        
        session = DiagnosticSession(
            session_id=session_id,
            user_id=user_id,
            created_at=datetime.now(),
            current_stage="initial_diagnosis",
            static_answers=answers
        )
        
        # Store in persistent Redis cache
        cache_result = cache_service.set_diagnostic_session(session_id, session.model_dump())

        if not cache_result:
            logging.error(f"❌ Failed to cache diagnostic session: {session_id}")
            return None  # Return None to indicate failure

        logging.info(f"✅ Created and cached diagnostic session: {session_id} with {len(answers)} answers.")

        return session_id
    
    @staticmethod
    def get_diagnostic_session(session_id: str) -> Optional[DiagnosticSession]:
        """Retrieves a diagnostic session by ID from the persistent Redis cache."""
        session_data = cache_service.get_diagnostic_session(session_id)
        if session_data:
            return DiagnosticSession(**session_data)
        
        logging.warning(f"Session {session_id} not found in cache.")
        return None
    
    @staticmethod
    def update_session_stage(session_id: str, stage: str) -> bool:
        """Updates the current stage of a diagnostic session in the cache."""
        session = PreAnalysisManager.get_diagnostic_session(session_id)
        if session:
            session.current_stage = stage
            cache_service.set_diagnostic_session(session_id, session.model_dump())
            logging.info(f"Updated session {session_id} to stage: {stage}")
            return True
            
        logging.warning(f"Cannot update stage for session {session_id} - session not found in cache")
        return False
    
    # --- REMOVED ENTIRE `generate_initial_diagnosis` FLOW ---
    # The logic for a pre-image, text-only diagnosis was a deviation
    # from the required application flow and has been surgically removed.
    # The correct flow is: Questions -> Image -> Combined Analysis.
