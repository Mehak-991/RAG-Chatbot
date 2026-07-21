"""FastAPI Auth Router for login, registration, and user session state."""

from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from app.auth import register_user, authenticate_user, get_current_user

router = APIRouter(prefix="/api/auth", tags=["Auth"])

class AuthPayload(BaseModel):
    username: str
    password: str
    email: Optional[str] = None

@router.post("/register")
async def register_endpoint(payload: AuthPayload):
    if not payload.username or not payload.password:
        raise HTTPException(status_code=400, detail="Username and password required.")
    return {
        "status": "success",
        "data": register_user(payload.username, payload.password, payload.email)
    }

@router.post("/login")
async def login_endpoint(payload: AuthPayload):
    if not payload.username or not payload.password:
        raise HTTPException(status_code=400, detail="Username and password required.")
    return {
        "status": "success",
        "data": authenticate_user(payload.username, payload.password)
    }

@router.get("/me")
async def me_endpoint(current_user: dict = Depends(get_current_user)):
    return {
        "status": "success",
        "user": current_user
    }
