import logging
from typing import Dict, List, Any, Optional
from PIL import Image
from datetime import datetime
from cache_service import cache_service
from session_utils import generate_chatbot_session_id

# ✅ NEW: In-memory session store (no caching for questions)
_active_sessions: Dict[str, 'ChatbotSession'] = {}

class ChatbotSession:
    """Manages an interactive diagnostic conversation session."""
    
    def __init__(self, session_id: str, initial_image: Image.Image, initial_diagnosis: Dict[str, Any], analysis_id: Optional[int] = None):
        self.session_id = session_id
        self.image = initial_image
        self.initial_diagnosis = initial_diagnosis
        self.analysis_id = analysis_id
        self.conversation_history: List[Dict[str, Any]] = []
        self.current_questions: List[Dict[str, Any]] = []
        self.refined_diagnosis: Optional[Dict[str, Any]] = None
        self.treatment_recommendations: Optional[Dict[str, Any]] = None
        self.is_complete = False
        self.created_at = datetime.now()
        self.flow_stage: str = "validation"
        self.question_history: Dict[str, str] = {}  # ✅ NEW: Permanent question ID -> text mapping
        
        self.conversation_history.append({
            "type": "initial_diagnosis",
            "content": initial_diagnosis,
            "timestamp": datetime.now().isoformat()
        })

    def to_dict(self) -> Dict[str, Any]:
        """Serialize the session object to a dictionary for caching."""
        return {
            "session_id": self.session_id,
            "initial_diagnosis": self.initial_diagnosis,
            "analysis_id": self.analysis_id,
            "conversation_history": self.conversation_history,
            "current_questions": self.current_questions,
            "refined_diagnosis": self.refined_diagnosis,
            "treatment_recommendations": self.treatment_recommendations,
            "is_complete": self.is_complete,
            "created_at": self.created_at.isoformat(),
            "flow_stage": self.flow_stage,
            "question_history": self.question_history  # ✅ NEW: Include question history in serialization
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any], image: Image.Image) -> "ChatbotSession":
        """Deserialize a dictionary back into a ChatbotSession object."""
        session = cls(
            session_id=data["session_id"],
            initial_image=image,
            initial_diagnosis=data["initial_diagnosis"],
            analysis_id=data.get("analysis_id")
        )
        session.conversation_history = data.get("conversation_history", [])
        session.current_questions = data.get("current_questions", [])
        session.refined_diagnosis = data.get("refined_diagnosis")
        session.treatment_recommendations = data.get("treatment_recommendations")
        session.is_complete = data.get("is_complete", False)
        session.created_at = datetime.fromisoformat(data["created_at"])
        session.flow_stage = data.get("flow_stage", "validation")
        session.question_history = data.get("question_history", {})  # ✅ NEW: Restore question history
        return session

    def add_user_response(self, response: Dict[str, Any]):
        """
        Adds a user's response to the conversation history with improved question matching.
        """
        question_id = response.get("question_id")
        question_index = response.get("question_index")
        answer = response.get("answer")

        entry = {"answer": answer, "type": "user_response", "question_id": question_id}
        
        question_text = None  # ✅ NO FALLBACKS - will fail explicitly if not found

        # 1. Try to find question by ID first (most reliable) - check question history first
        if question_id:
            # ✅ Check permanent question history first
            if question_id in self.question_history:
                question_text = self.question_history[question_id]
                logging.info(f"✅ QUESTION LOOKUP: Found in question_history: '{question_text[:50]}...'")
            else:
                # Check current questions
                for q in self.current_questions:
                    if q.get("question_id") == question_id:
                        question_text = q.get("question_text")
                        if question_text:
                            logging.info(f"✅ QUESTION LOOKUP: Found in current_questions: '{question_text[:50]}...'")
                        break
        
        # 2. If no ID match, try to find by index
        elif isinstance(question_index, int) and 0 <= question_index < len(self.current_questions):
            question_data = self.current_questions[question_index]
            question_text = question_data.get("question_text")
            if question_text:
                logging.info(f"✅ QUESTION LOOKUP: Found by index {question_index}: '{question_text[:50]}...'")
            
        # 3. Last resort: If there is only ONE question left, assume the answer is for that question
        elif len(self.current_questions) == 1:
            question_text = self.current_questions[0].get("question_text")
            if question_text:
                logging.info(f"✅ QUESTION LOOKUP: Found as single remaining question: '{question_text[:50]}...'")

        # ✅ CRITICAL: NO FALLBACKS - Fail explicitly if question text not found
        if not question_text:
            error_msg = f"❌ CRITICAL ERROR: Cannot find question text for question_id='{question_id}', question_index='{question_index}'"
            logging.error(error_msg)
            logging.error(f"❌ Available question_history keys: {list(self.question_history.keys())}")
            logging.error(f"❌ Available current_questions: {[q.get('question_id') for q in self.current_questions]}")
            raise ValueError(error_msg)
        
        entry["question"] = question_text
        self.conversation_history.append(entry)
        
        # 🔍 ENHANCED DEBUG: Log user response details
        logging.info(f"Added user response. History length: {len(self.conversation_history)}")
        logging.info(f"🔍 DEBUG: Added response - Q_ID={question_id}, Answer='{answer}', Question_Text='{question_text[:50]}...'")
        logging.info(f"🔍 DEBUG: Current questions available for lookup: {len(self.current_questions)}")
        if self.current_questions:
            for i, q in enumerate(self.current_questions[:3]):  # Show first 3
                logging.info(f"🔍 DEBUG: Current Q{i+1}: ID={q.get('question_id')}, Text='{q.get('question_text', '')[:30]}...'")
        else:
            logging.info(f"🔍 DEBUG: No current questions available for text lookup")

    def store_questions(self, questions: List[Dict[str, Any]]):
        """
        ✅ NEW: Store questions permanently in question history for future reference.
        This prevents question text loss when current_questions is cleared.
        """
        for question in questions:
            question_id = question.get("question_id")
            question_text = question.get("question_text")
            if question_id and question_text:
                self.question_history[question_id] = question_text
                logging.info(f"✅ STORED: Question ID '{question_id}' -> '{question_text[:50]}...'")
        
        logging.info(f"✅ QUESTION STORAGE: Now tracking {len(self.question_history)} questions in history")

    def get_conversation_context(self) -> str:
        """Generate conversation context for MedGemma."""
        context_parts = []
        if self.initial_diagnosis:
            context_parts.append(f"Initial Diagnosis: {self.initial_diagnosis.get('primary_diagnosis', 'Unknown')}")
            context_parts.append(f"Confidence: {self.initial_diagnosis.get('confidence', 'Unknown')}")
        
        # ✅ DEBUG: Log what's being included in context
        user_response_count = 0
        for entry in self.conversation_history:
            if entry["type"] == "user_response":
                user_response_count += 1
                context_parts.append(f"Q: {entry['question']}")
                response = entry['answer']
                if isinstance(response, list):
                    response_str = ", ".join(response)
                    context_parts.append(f"A: {response_str}")
                else:
                    context_parts.append(f"A: {response}")
        
        # ✅ DEBUG: Log context generation details
        context_text = "\n".join(context_parts)
        logging.info(f"✅ CONTEXT GENERATION: Built context with {user_response_count} Q&A pairs from conversation history")
        logging.info(f"✅ CONTEXT GENERATION: Question history has {len(self.question_history)} stored questions")
        logging.info(f"✅ CONTEXT GENERATION: Total context length: {len(context_text)} characters")
        
        return "\n".join(context_parts)

# ✅ NEW: In-memory session management functions (no caching for questions)
def store_session_in_memory(session: 'ChatbotSession'):
    """Store session in memory without caching"""
    _active_sessions[session.session_id] = session
    logging.info(f"✅ MEMORY STORE: Session {session.session_id} stored in memory with {len(session.question_history)} questions")

def get_session_from_memory(session_id: str) -> Optional['ChatbotSession']:
    """Get session from memory"""
    session = _active_sessions.get(session_id)
    if session:
        logging.info(f"✅ MEMORY GET: Retrieved session {session_id} from memory with {len(session.question_history)} questions")
        return session
    else:
        logging.warning(f"❌ MEMORY GET: Session {session_id} not found in memory")
        return None

def remove_session_from_memory(session_id: str):
    """Remove session from memory when complete"""
    if session_id in _active_sessions:
        del _active_sessions[session_id]
        logging.info(f"✅ MEMORY CLEANUP: Removed session {session_id} from memory")

# Session management functions (Now using In-Memory Store - NO CACHING)
def create_chatbot_session(session_id: str, image: Image.Image, initial_diagnosis: Dict[str, Any], analysis_id: Optional[int] = None) -> ChatbotSession:
    """Create a new chatbot session and store in memory (no caching for questions)."""
    logging.info(f"🚀 CREATING CHATBOT SESSION: {session_id}")
    logging.info(f"📊 Initial diagnosis type: {type(initial_diagnosis)}")
    logging.info(f"📊 Analysis ID: {analysis_id}")
    
    try:
        session = ChatbotSession(session_id, image, initial_diagnosis, analysis_id)
        logging.info(f"✅ ChatbotSession object created successfully")
        
        # ✅ NEW: Store in memory instead of cache
        store_session_in_memory(session)
        
        return session
        
    except Exception as e:
        logging.error(f"❌ CHATBOT SESSION CREATION ERROR: {session_id} - {e}", exc_info=True)
        raise

def get_chatbot_session(session_id: str) -> Optional[ChatbotSession]:
    """Get existing chatbot session from memory (no caching)."""
    logging.info(f"🔍 GETTING CHATBOT SESSION: {session_id}")
    
    # ✅ NEW: Get from memory instead of cache
    session = get_session_from_memory(session_id)
    
    return session
