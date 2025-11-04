from functools import wraps
from typing import List, Optional
from fastapi import HTTPException, Depends, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session
from jose import JWTError, jwt
import os
from datetime import datetime

from database import get_db
from models import User

# Constants
SECRET_KEY = os.getenv("SECRET_KEY", "your-secret-key-for-development-only")
ALGORITHM = "HS256"

# OAuth2 scheme
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="api/auth/token")

# Define roles and their permissions
ROLES = {
    "super_admin": {
        "permissions": [
            # Ultimate access - all permissions
            "manage_super_admins",
            "manage_admins", 
            "manage_doctors",
            "manage_users",
            "view_all_data",
            "modify_all_data",
            "delete_all_data",
            "manage_system",
            "view_system_metrics",
            "override_security",
            "access_logs",
            "system_configuration",
            "database_management",
            "backup_restore"
        ]
    },
    "admin": {
        "permissions": [
            "manage_doctors",
            "view_all_analyses", 
            "manage_system",
            "view_system_metrics"
        ]
    },
    "doctor": {
        "permissions": [
            "view_patient_analyses",
            "create_analyses",
            "view_own_profile"
        ]
    },
    "user": {
        "permissions": [
            "create_analyses",
            "view_own_profile",
            "view_own_analyses"
        ]
    }
}

class RoleChecker:
    """Role-based access control checker."""
    
    def __init__(self, allowed_roles: List[str]):
        self.allowed_roles = allowed_roles
    
    def __call__(self, current_user: User):
        if current_user.role not in self.allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Access denied. Required roles: {', '.join(self.allowed_roles)}"
            )
        return current_user

def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)) -> User:
    """Get the current authenticated user from JWT token."""
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id: str = payload.get("sub")
        if user_id is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception
    
    # Get user from database
    user = db.query(User).filter(User.id == int(user_id)).first()
    if user is None:
        raise credentials_exception
    
    # Check if user is active
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is inactive"
        )
    
    # Update last login
    user.last_login = datetime.utcnow()
    db.commit()
    
    return user

def get_current_active_user(current_user: User = Depends(get_current_user)) -> User:
    """Get current active user."""
    if not current_user.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Inactive user"
        )
    return current_user

def require_role(allowed_roles: List[str]):
    """Decorator to require specific roles for endpoint access."""
    def role_dependency(current_user: User = Depends(get_current_user)):
        # Super admin can access everything
        if current_user.role == "super_admin":
            return current_user
        
        if current_user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Access denied. Required roles: {', '.join(allowed_roles)}"
            )
        return current_user
    return role_dependency

def require_admin():
    """Shortcut decorator for admin-only endpoints."""
    return require_role(["admin", "super_admin"])

def require_super_admin():
    """Shortcut decorator for super admin-only endpoints."""
    return require_role(["super_admin"])

def require_admin_or_super():
    """Shortcut decorator for admin or super admin access."""
    return require_role(["admin", "super_admin"])

def require_doctor_or_admin():
    """Shortcut decorator for doctor or admin access."""
    return require_role(["doctor", "admin", "super_admin"])

def has_permission(user: User, permission: str) -> bool:
    """Check if user has a specific permission."""
    # Super admin has ALL permissions
    if user.role == "super_admin":
        return True
    
    if user.role not in ROLES:
        return False
    
    return permission in ROLES[user.role]["permissions"]

def check_permission(permission: str):
    """Dependency to check if current user has a specific permission."""
    def permission_checker(current_user: User = Depends(get_current_user)):
        if not has_permission(current_user, permission):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Permission denied. Required permission: {permission}"
            )
        return current_user
    return permission_checker

def get_user_full_name(user: User) -> str:
    """Get user's full name or email if name not available."""
    if user.first_name and user.last_name:
        return f"{user.first_name} {user.last_name}"
    elif user.first_name:
        return user.first_name
    else:
        return user.email

def can_access_user_data(current_user: User, target_user_id: int) -> bool:
    """Check if current user can access data for target user."""
    # Super admin can access ALL data without restrictions
    if current_user.role == "super_admin":
        return True
    
    # Admins can access all data
    if current_user.role == "admin":
        return True
    
    # Users can only access their own data
    return current_user.id == target_user_id

def is_super_admin(user: User) -> bool:
    """Check if user is a super admin."""
    return user.role == "super_admin"

def can_manage_user_role(current_user: User, target_role: str) -> bool:
    """Check if current user can manage users with target role."""
    # Super admin can manage ANY role including other super admins
    if current_user.role == "super_admin":
        return True
    
    # Regular admins cannot manage super admins or other admins
    if current_user.role == "admin":
        return target_role in ["doctor", "user"]
    
    return False 