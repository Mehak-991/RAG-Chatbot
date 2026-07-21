"""Authentication and user management module with JWT tokens."""

import json
import os
import hashlib
import hmac
import base64
import time
from typing import Dict, Any, Optional
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from app.config import JWT_SECRET, JWT_ALGORITHM, ACCESS_TOKEN_EXPIRE_HOURS, DATA_DIR

USERS_FILE = DATA_DIR / "users.json"
security = HTTPBearer(auto_error=False)

def _load_users() -> Dict[str, Dict[str, Any]]:
    if USERS_FILE.exists():
        try:
            with open(USERS_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}
    return {}

def _save_users(users: Dict[str, Dict[str, Any]]) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    with open(USERS_FILE, "w", encoding="utf-8") as f:
        json.dump(users, f, indent=2)

def hash_password(password: str, salt: str = "langchain_salt") -> str:
    """Hash password using SHA-256 with salt."""
    return hashlib.sha256((password + salt + JWT_SECRET).encode("utf-8")).hexdigest()

def create_access_token(user_id: str, username: str) -> str:
    """Create a signed JWT token."""
    header = {"alg": "HS256", "typ": "JWT"}
    payload = {
        "sub": user_id,
        "username": username,
        "exp": int(time.time()) + (ACCESS_TOKEN_EXPIRE_HOURS * 3600),
        "iat": int(time.time())
    }
    
    b64_header = base64.urlsafe_b64encode(json.dumps(header).encode()).decode().rstrip("=")
    b64_payload = base64.urlsafe_b64encode(json.dumps(payload).encode()).decode().rstrip("=")
    
    signature_input = f"{b64_header}.{b64_payload}".encode()
    signature = hmac.new(JWT_SECRET.encode(), signature_input, hashlib.sha256).digest()
    b64_signature = base64.urlsafe_b64encode(signature).decode().rstrip("=")
    
    return f"{b64_header}.{b64_payload}.{b64_signature}"

def decode_access_token(token: str) -> Optional[Dict[str, Any]]:
    """Decode and verify signed JWT token."""
    try:
        parts = token.split(".")
        if len(parts) != 3:
            return None
        
        b64_header, b64_payload, b64_signature = parts
        
        # Verify signature
        signature_input = f"{b64_header}.{b64_payload}".encode()
        expected_sig = hmac.new(JWT_SECRET.encode(), signature_input, hashlib.sha256).digest()
        
        # Add padding back
        b64_sig_padded = b64_signature + "=" * (-len(b64_signature) % 4)
        actual_sig = base64.urlsafe_b64decode(b64_sig_padded)
        
        if not hmac.compare_digest(expected_sig, actual_sig):
            return None
        
        # Decode payload
        b64_payload_padded = b64_payload + "=" * (-len(b64_payload) % 4)
        payload_data = json.loads(base64.urlsafe_b64decode(b64_payload_padded).decode())
        
        # Check expiration
        if payload_data.get("exp", 0) < time.time():
            return None
            
        return payload_data
    except Exception:
        return None

def register_user(username: str, password: str, email: Optional[str] = None) -> Dict[str, Any]:
    """Register a new user."""
    users = _load_users()
    username_clean = username.strip().lower()
    
    for uid, udata in users.items():
        if udata.get("username", "").lower() == username_clean:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Username already registered."
            )
            
    user_id = f"usr_{hashlib.md5(username_clean.encode()).hexdigest()[:10]}"
    hashed_pwd = hash_password(password)
    
    user_data = {
        "user_id": user_id,
        "username": username.strip(),
        "email": email or "",
        "hashed_password": hashed_pwd,
        "created_at": time.time()
    }
    
    users[user_id] = user_data
    _save_users(users)
    
    token = create_access_token(user_id, username.strip())
    return {
        "user_id": user_id,
        "username": username.strip(),
        "token": token
    }

def authenticate_user(username: str, password: str) -> Dict[str, Any]:
    """Authenticate existing user and return token."""
    users = _load_users()
    username_clean = username.strip().lower()
    hashed_pwd = hash_password(password)
    
    for uid, udata in users.items():
        if udata.get("username", "").lower() == username_clean:
            if udata.get("hashed_password") == hashed_pwd:
                token = create_access_token(uid, udata.get("username"))
                return {
                    "user_id": uid,
                    "username": udata.get("username"),
                    "token": token
                }
            else:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Invalid credentials."
                )
                
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="User not found."
    )

def get_current_user(credentials: Optional[HTTPAuthorizationCredentials] = Depends(security)) -> Dict[str, Any]:
    """FastAPI Dependency requiring a valid JWT token."""
    if not credentials or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication token required."
        )
        
    token = credentials.credentials
    payload = decode_access_token(token)
    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token."
        )
        
    return {
        "user_id": payload["sub"],
        "username": payload["username"]
    }

def get_optional_user(credentials: Optional[HTTPAuthorizationCredentials] = Depends(security)) -> Dict[str, Any]:
    """FastAPI Dependency for optional authentication fallback."""
    if credentials and credentials.credentials:
        payload = decode_access_token(credentials.credentials)
        if payload:
            return {
                "user_id": payload["sub"],
                "username": payload["username"]
            }
    return {
        "user_id": "default_user",
        "username": "Guest User"
    }
