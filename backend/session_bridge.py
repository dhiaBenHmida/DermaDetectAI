"""
Session Bridge Manager for DermaDetectAISkinAI
Unifies pre-analysis and chatbot session management systems.
Enhanced with persistent session history storage.
"""

import logging
from typing import Dict, Any, Optional, List
from PIL import Image
from datetime import datetime

# Import session systems
from pre_analysis_logic import PreAnalysisManager
from chatbot_session_manager import ChatbotSession, create_chatbot_session, get_chatbot_session
from session_storage_service import SessionStorageService
from database import get_db
import cache_service  # Use the centralized cache service


class UnifiedSessionData:
    """Unified session data combining pre-analysis and chatbot information"""
    
    def __init__(self, session_id: str):
        self.session_id = session_id
        self.pre_analysis_session = None
        self.chatbot_session = None
        self.is_linked = False
        
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for API responses"""
        return {
            "session_id": self.session_id,
            "pre_analysis_available": self.pre_analysis_session is not None,
            "chatbot_available": self.chatbot_session is not None,
            "is_linked": self.is_linked,
            "static_answers": getattr(self.pre_analysis_session, 'static_answers', []) if self.pre_analysis_session else [],
            "initial_diagnosis": getattr(self.pre_analysis_session, 'initial_diagnosis', None) if self.pre_analysis_session else None,
            "conversation_history": getattr(self.chatbot_session, 'conversation_history', []) if self.chatbot_session else [],
            "analysis_id": getattr(self.chatbot_session, 'analysis_id', None) if self.chatbot_session else None
        }


class SessionBridge:
    """
    Bridges pre-analysis and chatbot session management systems.
    Provides unified session operations across both systems.
    """
    
    # In-memory linking is removed in favor of unified session IDs in Redis.
    
    @staticmethod
    def migrate_pre_analysis_to_chatbot(
        pre_session_id: str,
        image: Image.Image,
        initial_diagnosis: Dict[str, Any],
        analysis_id: Optional[int] = None
    ) -> Optional[str]:
        """
        Migrates a pre-analysis session to the chatbot system.
        Creates a new chatbot session with pre-analysis context.
        
        Args:
            pre_session_id: Pre-analysis session ID
            image: PIL Image for chatbot session
            initial_diagnosis: Real diagnosis data from image analysis
            analysis_id: Optional analysis ID to link
            
        Returns:
            str: Chatbot session ID if successful, None if failed
        """
        try:
            logging.info(f"🔄 SESSION BRIDGE - Starting migration for session: {pre_session_id}")
            logging.info(f"📊 Migration params - Image size: {image.size if image else 'None'}, Analysis ID: {analysis_id}")
            logging.info(f"📊 Initial diagnosis type: {type(initial_diagnosis)}, Keys: {list(initial_diagnosis.keys()) if isinstance(initial_diagnosis, dict) else 'Not dict'}")
            
            # Get pre-analysis session
            pre_session = PreAnalysisManager.get_diagnostic_session(pre_session_id)
            if not pre_session:
                logging.error(f"❌ SESSION BRIDGE - Pre-analysis session {pre_session_id} not found in cache")
                return None
            
            logging.info(f"✅ SESSION BRIDGE - Found pre-analysis session: {pre_session_id}")
            
            # Check if a chatbot session already exists with this ID
            existing_chatbot = get_chatbot_session(pre_session_id)
            if existing_chatbot:
                logging.info(f"♻️ SESSION BRIDGE - Using existing chatbot session {pre_session_id}")
                return pre_session_id
            
            logging.info(f"🔄 SESSION BRIDGE - No existing chatbot session found, creating new one")
            
            # Use the real initial diagnosis passed from analysis_logic
            # Add pre-analysis context metadata to the diagnosis
            initial_diagnosis["static_context"] = True
            initial_diagnosis["pre_analysis_session_id"] = pre_session_id
            
            # Create chatbot session with pre-analysis context
            # Use pre_session_id as chatbot session ID for consistency
            logging.info(f"🚀 SESSION BRIDGE - About to call create_chatbot_session with ID: {pre_session_id}")
            
            chatbot_session = create_chatbot_session(
                session_id=pre_session_id,  # ✅ SAME ID for continuity
                image=image,
                initial_diagnosis=initial_diagnosis,
                analysis_id=analysis_id
            )
            
            logging.info(f"✅ SESSION BRIDGE - Chatbot session created successfully: {type(chatbot_session)}")
            
            # Linking is now implicit through the unified session ID in Redis.
            
            # Add static context to chatbot session
            if pre_session.static_answers:
                logging.info(f"📝 SESSION BRIDGE - Adding {len(pre_session.static_answers)} static answers to conversation history")
                chatbot_session.conversation_history.append({
                    "type": "static_context",
                    "content": {
                        "static_answers": [answer.dict() for answer in pre_session.static_answers],
                        "migrated_from_pre_analysis": True
                    },
                    "timestamp": datetime.now().isoformat()
                })
                
                # Save the updated session back to cache with static context
                from cache_service import cache_service
                cache_result = cache_service.set_chatbot_session(pre_session_id, chatbot_session.to_dict())
                logging.info(f"💾 SESSION BRIDGE - Saved updated session with static context: {cache_result}")
            else:
                logging.info(f"📝 SESSION BRIDGE - No static answers to add")
            
            logging.info(f"✅ SESSION BRIDGE - Migration completed successfully: {pre_session_id}")
            return pre_session_id  # Return same ID for consistency
            
        except Exception as e:
            logging.error(f"❌ SESSION BRIDGE - Migration failed: {e}")
            return None
    
    @staticmethod
    def _get_session_storage() -> Optional[SessionStorageService]:
        """Get session storage service with database connection"""
        try:
            db = next(get_db())
            return SessionStorageService(db)
        except Exception as e:
            logging.error(f"❌ Failed to get session storage service: {e}")
            return None
    
    @staticmethod
    def save_session_analysis_start(session_id: str, static_answers: List[Dict], 
                                   analysis_id: int, doctor_id: Optional[int] = None) -> bool:
        """Save session when analysis starts with static questions"""
        try:
            storage = SessionBridge._get_session_storage()
            if storage:
                result = storage.save_session_start(session_id, static_answers, analysis_id, doctor_id)
                if result:
                    logging.info(f"✅ SESSION BRIDGE - Saved session start for {session_id}")
                return result
            return False
        except Exception as e:
            logging.error(f"❌ SESSION BRIDGE - Failed to save session start {session_id}: {e}")
            return False
    
    @staticmethod
    def update_session_image_capture(session_id: str, face_detected: bool = True) -> bool:
        """Update session with image capture step"""
        try:
            storage = SessionBridge._get_session_storage()
            if storage:
                result = storage.update_session_image_capture(session_id, "good", face_detected)
                if result:
                    logging.info(f"✅ SESSION BRIDGE - Updated image capture for {session_id}")
                return result
            return False
        except Exception as e:
            logging.error(f"❌ SESSION BRIDGE - Failed to update image capture {session_id}: {e}")
            return False
    
    @staticmethod
    def save_ai_questions_batch(session_id: str, questions: List[Dict], answers: List[Dict], 
                               batch_type: str = "follow_up", batch_number: int = 1) -> bool:
        """Save AI-generated questions and answers batch"""
        try:
            storage = SessionBridge._get_session_storage()
            if storage:
                # Build batch data structure
                batch_data = {
                    "batch_number": batch_number,
                    "batch_type": batch_type,
                    "questions": [],
                    "completion_time_seconds": None
                }
                
                # Combine questions and answers
                for i, question in enumerate(questions):
                    answer = answers[i] if i < len(answers) else None
                    batch_data["questions"].append({
                        "question_id": f"q{i+1}_batch{batch_number}",
                        "question_text": question.get("question", ""),
                        "answer": answer.get("answer", "") if answer else "",
                        "timestamp": datetime.utcnow().isoformat()
                    })
                
                result = storage.update_session_ai_questions(session_id, batch_data, batch_number)
                if result:
                    logging.info(f"✅ SESSION BRIDGE - Saved AI questions batch {batch_number} for {session_id}")
                return result
            return False
        except Exception as e:
            logging.error(f"❌ SESSION BRIDGE - Failed to save AI questions {session_id}: {e}")
            return False
    
    @staticmethod
    def complete_session_with_results(session_id: str, final_diagnosis: Dict[str, Any], 
                                     treatment_plan: Dict[str, Any]) -> bool:
        """Complete session with final diagnosis and treatment"""
        try:
            storage = SessionBridge._get_session_storage()
            if storage:
                result = storage.complete_session(session_id, final_diagnosis, treatment_plan)
                if result:
                    logging.info(f"✅ SESSION BRIDGE - Completed session {session_id}")
                return result
            return False
        except Exception as e:
            logging.error(f"❌ SESSION BRIDGE - Failed to complete session {session_id}: {e}")
            return False
    
    @staticmethod
    def get_unified_session_data(session_id: str) -> Optional[UnifiedSessionData]:
        """
        Gets unified session data from both pre-analysis and chatbot systems.
        
        Args:
            session_id: Session ID to look up
            
        Returns:
            UnifiedSessionData: Combined session information or None if not found
        """
        try:
            unified_data = UnifiedSessionData(session_id)
            
            # Try to get pre-analysis session
            try:
                unified_data.pre_analysis_session = PreAnalysisManager.get_diagnostic_session(session_id)
            except Exception as e:
                logging.debug(f"Pre-analysis session {session_id} not found: {e}")
            
            # Try to get chatbot session
            try:
                unified_data.chatbot_session = get_chatbot_session(session_id)
            except Exception as e:
                logging.debug(f"Chatbot session {session_id} not found: {e}")
            
            # Check if sessions are linked
            unified_data.is_linked = unified_data.pre_analysis_session is not None and \
                                     unified_data.chatbot_session is not None
            
            # Return data if at least one session exists
            if unified_data.pre_analysis_session or unified_data.chatbot_session:
                return unified_data
            
            logging.warning(f"⚠️ SESSION BRIDGE - No session data found for {session_id}")
            return None
            
        except Exception as e:
            logging.error(f"❌ SESSION BRIDGE - Failed to get unified session data: {e}")
            return None
    
    @staticmethod
    def ensure_chatbot_session_exists(
        session_id: str,
        image: Optional[Image.Image] = None,
        analysis_id: Optional[int] = None
    ) -> bool:
        """
        Ensures a chatbot session exists for the given session ID.
        Creates one from pre-analysis session if needed.
        
        Args:
            session_id: Session ID to ensure exists
            image: PIL Image for chatbot session creation
            analysis_id: Optional analysis ID to link
            
        Returns:
            bool: True if chatbot session exists or was created
        """
        try:
            # Check if chatbot session already exists
            existing_chatbot = get_chatbot_session(session_id)
            if existing_chatbot:
                logging.info(f"✅ SESSION BRIDGE - Chatbot session {session_id} already exists")
                return True
            
            # Try to migrate from pre-analysis session
            if image:
                migrated_id = SessionBridge.migrate_pre_analysis_to_chatbot(
                    session_id, image, analysis_id
                )
                if migrated_id:
                    logging.info(f"✅ SESSION BRIDGE - Created chatbot session from pre-analysis: {session_id}")
                    return True
            
            logging.warning(f"⚠️ SESSION BRIDGE - Could not ensure chatbot session exists for {session_id}")
            return False
            
        except Exception as e:
            logging.error(f"❌ SESSION BRIDGE - Failed to ensure chatbot session: {e}")
            return False
    
    @staticmethod
    def cleanup_linked_sessions(session_id: str) -> bool:
        """
        Cleans up the unified session from Redis.
        
        Args:
            session_id: Session ID to cleanup
            
        Returns:
            bool: True if cleanup was successful
        """
        try:
            # A single delete call cleans both pre-analysis and chatbot stages
            # as they share a session ID in Redis.
            deleted = cache_service.delete_session(session_id)
            if deleted:
                logging.info(f"🧹 SESSION BRIDGE - Cleaned up session {session_id} from Redis")
            else:
                logging.warning(f"⚠️ SESSION BRIDGE - Session {session_id} not found in Redis for cleanup.")
            
            return True  # Return True even if not found, as the state is clean.
            
        except Exception as e:
            logging.error(f"❌ SESSION BRIDGE - Cleanup failed for {session_id}: {e}")
            return False
    
    @staticmethod
    def get_session_stats() -> Dict[str, Any]:
        """
        Gets statistics about current session state from Redis.
        
        Returns:
            Dict with session statistics
        """
        try:
            # This requires a method to scan keys, which can be slow on large Redis instances.
            # For now, we'll return counts of the known session types.
            # This can be expanded in cache_service if more detailed stats are needed.
            pre_analysis_keys = cache_service.get_keys_by_prefix('pre-analysis:*')
            chatbot_keys = cache_service.get_keys_by_prefix('chatbot:*')

            return {
                "pre_analysis_sessions_in_cache": len(pre_analysis_keys),
                "chatbot_sessions_in_cache": len(chatbot_keys),
                "total_sessions_in_cache": len(pre_analysis_keys) + len(chatbot_keys)
            }
        except Exception as e:
            logging.error(f"❌ SESSION BRIDGE - Failed to get session stats: {e}")
            return {
                "error": str(e),
                "pre_analysis_sessions_in_cache": "unknown",
                "chatbot_sessions_in_cache": "unknown",
            }


# Utility functions for easy access
def get_unified_session(session_id: str) -> Optional[UnifiedSessionData]:
    """Convenience function to get unified session data"""
    return SessionBridge.get_unified_session_data(session_id)


def ensure_session_continuity(
    session_id: str,
    image: Optional[Image.Image] = None,
    analysis_id: Optional[int] = None
) -> bool:
    """Convenience function to ensure session continuity"""
    return SessionBridge.ensure_chatbot_session_exists(session_id, image, analysis_id)
