"""
Session Storage Service for DermaDetectAISkinAI
Handles persistence of complete analysis session history for doctor access.
"""

import logging
from typing import Dict, Any, Optional, List
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import desc

from database import get_db
from models import AnalysisSession, AnalysisResult, User

logger = logging.getLogger(__name__)

class SessionStorageService:
    """Service for storing and retrieving complete analysis session histories"""
    
    def __init__(self, db: Session):
        self.db = db
    
    def save_session_start(self, session_id: str, static_answers: List[Dict], analysis_id: int, 
                          doctor_id: Optional[int] = None) -> bool:
        """
        Save session when static questions are completed and analysis begins
        
        Args:
            session_id: Unique session identifier
            static_answers: List of static question answers
            analysis_id: ID of the analysis result this session belongs to
            doctor_id: ID of the doctor who initiated the session
            
        Returns:
            bool: True if saved successfully
        """
        try:
            # Build initial timeline
            timeline = {
                "session_id": session_id,
                "steps": [
                    {
                        "step": 1,
                        "stage": "static_questions",
                        "timestamp": datetime.utcnow().isoformat(),
                        "duration_seconds": None,  # Will be calculated
                        "questions_count": len(static_answers),
                        "completion_rate": 100  # Static questions always completed when we reach here
                    }
                ]
            }
            
            # Process static answers into structured format
            structured_answers = {
                "answers": static_answers,
                "completion_time_seconds": None,  # Will be calculated when available
                "completion_rate": 100,
                "total_questions": len(static_answers)
            }
            
            # Create session record
            session = AnalysisSession(
                analysis_id=analysis_id,
                session_id=session_id,
                static_questions_answers=structured_answers,
                session_timeline=timeline,
                total_questions_asked=len(static_answers),
                completion_status='in_progress',
                created_by_doctor_id=doctor_id
            )
            
            self.db.add(session)
            self.db.commit()
            
            logger.info(f"✅ Session {session_id} started and saved with {len(static_answers)} static answers")
            return True
            
        except Exception as e:
            logger.error(f"❌ Failed to save session start for {session_id}: {e}")
            self.db.rollback()
            return False
    
    def update_session_image_capture(self, session_id: str, image_quality: str = "good", 
                                   face_detected: bool = True) -> bool:
        """Update session with image capture step"""
        try:
            session = self.db.query(AnalysisSession).filter(
                AnalysisSession.session_id == session_id
            ).first()
            
            if not session:
                logger.error(f"Session {session_id} not found for image capture update")
                return False
            
            # Add image capture step to timeline
            timeline = session.session_timeline
            timeline["steps"].append({
                "step": 2,
                "stage": "image_capture",
                "timestamp": datetime.utcnow().isoformat(),
                "duration_seconds": None,  # Can be calculated later
                "image_quality": image_quality,
                "face_detected": face_detected
            })
            
            session.session_timeline = timeline
            self.db.commit()
            
            logger.info(f"✅ Session {session_id} updated with image capture")
            return True
            
        except Exception as e:
            logger.error(f"❌ Failed to update session image capture for {session_id}: {e}")
            self.db.rollback()
            return False
    
    def update_session_ai_questions(self, session_id: str, ai_questions_batch: Dict[str, Any],
                                   batch_number: int = 1) -> bool:
        """
        Update session with AI-generated questions and answers
        
        Args:
            session_id: Session identifier
            ai_questions_batch: Batch of AI questions and answers
            batch_number: Which batch this is (1, 2, 3, etc.)
            
        Returns:
            bool: True if updated successfully
        """
        try:
            session = self.db.query(AnalysisSession).filter(
                AnalysisSession.session_id == session_id
            ).first()
            
            if not session:
                logger.error(f"Session {session_id} not found for AI questions update")
                return False
            
            # Initialize or update AI questions data
            if session.ai_questions_answers is None:
                session.ai_questions_answers = {"batches": []}
            
            # Add this batch
            session.ai_questions_answers["batches"].append(ai_questions_batch)
            
            # Update total questions count
            ai_questions_count = sum(len(batch.get("questions", [])) for batch in session.ai_questions_answers["batches"])
            static_questions_count = len(session.static_questions_answers.get("answers", []))
            session.total_questions_asked = static_questions_count + ai_questions_count
            
            # Add AI questions step to timeline
            timeline = session.session_timeline
            timeline["steps"].append({
                "step": len(timeline["steps"]) + 1,
                "stage": f"ai_questions_batch_{batch_number}",
                "timestamp": datetime.utcnow().isoformat(),
                "duration_seconds": ai_questions_batch.get("completion_time_seconds"),
                "questions_count": len(ai_questions_batch.get("questions", [])),
                "batch_type": ai_questions_batch.get("batch_type", "unknown")
            })
            
            session.session_timeline = timeline
            self.db.commit()
            
            logger.info(f"✅ Session {session_id} updated with AI questions batch {batch_number}")
            return True
            
        except Exception as e:
            logger.error(f"❌ Failed to update AI questions for session {session_id}: {e}")
            self.db.rollback()
            return False
    
    def complete_session(self, session_id: str, final_diagnosis: Dict[str, Any], 
                        treatment_plan: Dict[str, Any]) -> bool:
        """
        Mark session as completed with final diagnosis and treatment
        
        Args:
            session_id: Session identifier
            final_diagnosis: Final diagnosis data
            treatment_plan: Treatment plan data
            
        Returns:
            bool: True if completed successfully
        """
        try:
            session = self.db.query(AnalysisSession).filter(
                AnalysisSession.session_id == session_id
            ).first()
            
            if not session:
                logger.error(f"Session {session_id} not found for completion")
                return False
            
            # Calculate total session duration
            if session.started_at:
                duration = datetime.utcnow() - session.started_at.replace(tzinfo=None)
                session.session_duration_seconds = int(duration.total_seconds())
            
            # Add final steps to timeline
            timeline = session.session_timeline
            current_time = datetime.utcnow().isoformat()
            
            # Final diagnosis step
            timeline["steps"].append({
                "step": len(timeline["steps"]) + 1,
                "stage": "final_diagnosis",
                "timestamp": current_time,
                "duration_seconds": None,
                "diagnosis_confidence": final_diagnosis.get("confidence", "unknown")
            })
            
            # Treatment plan step
            timeline["steps"].append({
                "step": len(timeline["steps"]) + 1,
                "stage": "treatment_plan",
                "timestamp": current_time,
                "duration_seconds": None,
                "treatment_categories": len(treatment_plan.get("treatment_categories", []))
            })
            
            # Mark as completed
            session.completion_status = 'completed'
            session.completed_at = datetime.utcnow()
            session.session_timeline = timeline
            
            self.db.commit()
            
            logger.info(f"✅ Session {session_id} marked as completed")
            return True
            
        except Exception as e:
            logger.error(f"❌ Failed to complete session {session_id}: {e}")
            self.db.rollback()
            return False
    
    def get_session_history(self, analysis_id: int, accessing_user_id: Optional[int] = None) -> Optional[Dict[str, Any]]:
        """
        Get complete session history for an analysis
        
        Args:
            analysis_id: Analysis result ID
            accessing_user_id: ID of user accessing the session (for tracking)
            
        Returns:
            Dict containing complete session history or None if not found
        """
        try:
            session = self.db.query(AnalysisSession).filter(
                AnalysisSession.analysis_id == analysis_id
            ).first()
            
            if not session:
                logger.warning(f"No session history found for analysis {analysis_id}")
                return None
            
            # Update access tracking
            if accessing_user_id:
                session.last_accessed_by = accessing_user_id
                session.access_count += 1
                self.db.commit()
            
            # Build comprehensive session data
            session_data = {
                "session_id": session.session_id,
                "analysis_id": session.analysis_id,
                "completion_status": session.completion_status,
                "started_at": session.started_at.isoformat() if session.started_at else None,
                "completed_at": session.completed_at.isoformat() if session.completed_at else None,
                "session_duration_seconds": session.session_duration_seconds,
                "total_questions_asked": session.total_questions_asked,
                "access_count": session.access_count,
                
                # Session Flow Data
                "static_questions_answers": session.static_questions_answers,
                "ai_questions_answers": session.ai_questions_answers,
                "session_timeline": session.session_timeline,
                
                # Metadata
                "created_by_doctor_id": session.created_by_doctor_id,
                "last_accessed_by": session.last_accessed_by
            }
            
            logger.info(f"✅ Retrieved session history for analysis {analysis_id}")
            return session_data
            
        except Exception as e:
            logger.error(f"❌ Failed to get session history for analysis {analysis_id}: {e}")
            return None
    
    def get_patient_session_summaries(self, patient_id: int, limit: int = 50) -> List[Dict[str, Any]]:
        """
        Get session summaries for all analyses of a patient
        
        Args:
            patient_id: Patient ID
            limit: Maximum number of sessions to return
            
        Returns:
            List of session summaries
        """
        try:
            # Get analysis results for patient with their sessions
            results = self.db.query(AnalysisResult, AnalysisSession).outerjoin(
                AnalysisSession, AnalysisResult.id == AnalysisSession.analysis_id
            ).filter(
                AnalysisResult.patient_id == patient_id
            ).order_by(desc(AnalysisResult.created_at)).limit(limit).all()
            
            summaries = []
            for analysis_result, session in results:
                summary = {
                    "analysis_id": analysis_result.id,
                    "created_at": analysis_result.created_at.isoformat(),
                    "face_detected": analysis_result.face_detected,
                    "summary": analysis_result.summary,
                    "has_session_history": session is not None
                }
                
                if session:
                    summary.update({
                        "session_id": session.session_id,
                        "completion_status": session.completion_status,
                        "total_questions_asked": session.total_questions_asked,
                        "session_duration_seconds": session.session_duration_seconds,
                        "completed_at": session.completed_at.isoformat() if session.completed_at else None
                    })
                
                summaries.append(summary)
            
            logger.info(f"✅ Retrieved {len(summaries)} session summaries for patient {patient_id}")
            return summaries
            
        except Exception as e:
            logger.error(f"❌ Failed to get session summaries for patient {patient_id}: {e}")
            return []
    
    def abandon_session(self, session_id: str, reason: str = "user_abandoned") -> bool:
        """Mark a session as abandoned"""
        try:
            session = self.db.query(AnalysisSession).filter(
                AnalysisSession.session_id == session_id
            ).first()
            
            if session:
                session.completion_status = 'abandoned'
                session.completed_at = datetime.utcnow()
                
                # Add abandonment to timeline
                timeline = session.session_timeline
                timeline["steps"].append({
                    "step": len(timeline["steps"]) + 1,
                    "stage": "abandoned",
                    "timestamp": datetime.utcnow().isoformat(),
                    "reason": reason
                })
                session.session_timeline = timeline
                
                self.db.commit()
                logger.info(f"✅ Session {session_id} marked as abandoned: {reason}")
                return True
            
            return False
            
        except Exception as e:
            logger.error(f"❌ Failed to abandon session {session_id}: {e}")
            self.db.rollback()
            return False


def get_session_storage_service(db: Session) -> SessionStorageService:
    """Factory function to get session storage service"""
    return SessionStorageService(db)
