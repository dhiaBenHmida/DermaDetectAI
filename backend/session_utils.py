"""
Session utilities for DermaDetectAISkinAI
Provides thread-safe, collision-resistant session ID generation
"""

import uuid
import logging
from typing import Optional

logger = logging.getLogger(__name__)

def generate_session_id(prefix: str = "") -> str:
    """
    Generate a unique session ID using UUID4.
    
    Args:
        prefix: Optional prefix for the session ID
        
    Returns:
        str: Unique session ID
        
    Examples:
        generate_session_id() -> "a1b2c3d4-e5f6-7890-abcd-ef1234567890"
        generate_session_id("temp") -> "temp_a1b2c3d4-e5f6-7890-abcd-ef1234567890"
    """
    session_uuid = str(uuid.uuid4())
    
    if prefix:
        session_id = f"{prefix}_{session_uuid}"
    else:
        session_id = session_uuid
    
    logger.debug(f"Generated session ID: {session_id[:20]}...")  # Log prefix for debugging
    return session_id

def generate_temp_session_id() -> str:
    """
    Generate a temporary session ID with 'temp' prefix.
    Used for fallback scenarios when session migration fails.
    
    Returns:
        str: Temporary session ID with format "temp_<uuid>"
    """
    return generate_session_id("temp")

def generate_chatbot_session_id() -> str:
    """
    Generate a chatbot session ID with 'session' prefix.
    Used for interactive diagnostic sessions.
    
    Returns:
        str: Chatbot session ID with format "session_<uuid>"
    """
    return generate_session_id("session")

def validate_session_id(session_id: str) -> bool:
    """
    Validate that a session ID follows expected format.
    
    Args:
        session_id: Session ID to validate
        
    Returns:
        bool: True if valid format, False otherwise
    """
    if not session_id or not isinstance(session_id, str):
        return False
    
    # Check minimum length (UUID is 36 chars, plus potential prefix)
    if len(session_id) < 36:
        return False
    
    # Check for valid UUID parts
    try:
        if "_" in session_id:
            # Has prefix, extract UUID part
            uuid_part = session_id.split("_", 1)[1]
        else:
            # No prefix, whole string should be UUID
            uuid_part = session_id
        
        # Validate UUID format
        uuid.UUID(uuid_part)
        return True
    except (ValueError, IndexError):
        return False

def is_temp_session(session_id: str) -> bool:
    """
    Check if a session ID is a temporary session.
    
    Args:
        session_id: Session ID to check
        
    Returns:
        bool: True if temporary session, False otherwise
    """
    return session_id.startswith("temp_") if session_id else False

def extract_uuid_from_session_id(session_id: str) -> Optional[str]:
    """
    Extract the UUID portion from a session ID.
    
    Args:
        session_id: Session ID to extract from
        
    Returns:
        str: UUID portion or None if invalid
    """
    if not validate_session_id(session_id):
        return None
    
    try:
        if "_" in session_id:
            return session_id.split("_", 1)[1]
        else:
            return session_id
    except IndexError:
        return None
