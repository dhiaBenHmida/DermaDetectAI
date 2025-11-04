"""
Password hashing and verification utilities for DermaDetectAISkinAI
"""
import bcrypt
from typing import Optional

def hash_password(password: str) -> str:
    """
    Hash a password using bcrypt
    
    Args:
        password: Plain text password
        
    Returns:
        Hashed password string
    """
    # Generate salt and hash password
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(password.encode('utf-8'), salt)
    return hashed.decode('utf-8')

def verify_password(password: str, hashed_password: str) -> bool:
    """
    Verify a password against its hash
    
    Args:
        password: Plain text password to verify
        hashed_password: Hashed password to check against
        
    Returns:
        True if password matches, False otherwise
    """
    try:
        return bcrypt.checkpw(password.encode('utf-8'), hashed_password.encode('utf-8'))
    except Exception:
        return False

def is_password_set(user) -> bool:
    """
    Check if a user has a password set
    
    Args:
        user: User object
        
    Returns:
        True if user has a password set, False otherwise
    """
    return user.password_hash is not None and user.password_hash.strip() != "" 