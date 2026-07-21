"""FastAPI Chat Router for RAG chat responses, memory management, and system diagnostics."""

from typing import List, Dict, Any, Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.auth import get_optional_user
from app.rag_chain import generate_rag_response
from app.memory_manager import memory_manager
from app.vector_store import vector_manager

router = APIRouter(prefix="/api", tags=["Chat"])

class ChatMessagePayload(BaseModel):
    role: str
    content: str

class ChatRequestPayload(BaseModel):
    message: str
    history: Optional[List[ChatMessagePayload]] = []
    session_id: Optional[str] = "default_session"

@router.post("/chat")
async def chat_endpoint(
    payload: ChatRequestPayload,
    current_user: dict = Depends(get_optional_user)
):
    if not payload.message or not payload.message.strip():
        raise HTTPException(status_code=400, detail="Message cannot be empty.")

    user_id = current_user["user_id"]
    session_id = payload.session_id or "default_session"
    
    # Format history for RAG pipeline
    history_dicts = [{"role": m.role, "content": m.content} for m in (payload.history or [])]

    try:
        result = await generate_rag_response(
            user_id=user_id,
            session_id=session_id,
            query=payload.message.strip(),
            history_payload=history_dicts
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"RAG execution error: {str(e)}")

@router.post("/chat/clear")
async def clear_chat_endpoint(
    session_id: Optional[str] = "default_session",
    current_user: dict = Depends(get_optional_user)
):
    user_id = current_user["user_id"]
    memory_manager.clear_history(user_id, session_id or "default_session")
    return {
        "status": "success",
        "message": "Chat session memory cleared."
    }

@router.get("/system/status")
async def system_status_endpoint(current_user: dict = Depends(get_optional_user)):
    user_id = current_user["user_id"]
    user_docs = vector_manager.get_user_documents_summary(user_id)
    
    return {
        "status": "online",
        "user_id": user_id,
        "username": current_user.get("username", "Guest"),
        "indexed_documents": len(user_docs),
        "total_chunks": sum(d.get("chunks", 0) for d in user_docs),
        "memory_engine": "Redis Engine" if memory_manager.redis_client else "In-Memory Session Engine",
        "vector_store": "FAISS / Cosine Multi-User Vector Index"
    }
