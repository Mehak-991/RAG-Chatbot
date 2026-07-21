"""FastAPI Routes for document upload, parsing, OCR, indexing, and management."""

import base64
import hashlib
import time
from pathlib import Path
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel

from app.auth import get_optional_user
from app.config import UPLOAD_DIR
from app.document_processor import process_file_to_chunks
from app.vector_store import vector_manager

router = APIRouter(prefix="/api", tags=["Documents"])

class Base64UploadPayload(BaseModel):
    filename: str
    content_base64: str

# Check if python-multipart is available
HAS_MULTIPART = False
try:
    import multipart
    HAS_MULTIPART = True
except ImportError:
    try:
        import python_multipart
        HAS_MULTIPART = True
    except ImportError:
        HAS_MULTIPART = False

if HAS_MULTIPART:
    from fastapi import UploadFile, File

    @router.post("/upload")
    async def upload_document_endpoint(
        file: UploadFile = File(...),
        current_user: dict = Depends(get_optional_user)
    ):
        if not file or not file.filename:
            raise HTTPException(status_code=400, detail="No file provided.")

        user_id = current_user["user_id"]
        filename = file.filename
        file_id = f"doc_{hashlib.md5((filename + str(time.time())).encode()).hexdigest()[:10]}"

        user_upload_dir = UPLOAD_DIR / user_id
        user_upload_dir.mkdir(parents=True, exist_ok=True)
        save_path = user_upload_dir / f"{file_id}_{filename}"

        try:
            content = await file.read()
            with open(save_path, "wb") as f:
                f.write(content)
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Failed to save upload: {str(e)}")

        try:
            chunks, doc_info = process_file_to_chunks(save_path, file_id, user_id)
            vector_manager.add_documents(user_id, chunks)

            return {
                "status": "success",
                "message": f"Successfully indexed '{filename}' ({doc_info['total_chunks']} chunks)",
                "data": doc_info
            }
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Document processing error: {str(e)}")

else:
    @router.post("/upload")
    async def upload_document_fallback(
        payload: Base64UploadPayload,
        current_user: dict = Depends(get_optional_user)
    ):
        if not payload.filename or not payload.content_base64:
            raise HTTPException(status_code=400, detail="Filename and content_base64 required.")

        user_id = current_user["user_id"]
        filename = payload.filename
        file_id = f"doc_{hashlib.md5((filename + str(time.time())).encode()).hexdigest()[:10]}"

        user_upload_dir = UPLOAD_DIR / user_id
        user_upload_dir.mkdir(parents=True, exist_ok=True)
        save_path = user_upload_dir / f"{file_id}_{filename}"

        try:
            content = base64.b64decode(payload.content_base64)
            with open(save_path, "wb") as f:
                f.write(content)
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Failed to save decoded upload: {str(e)}")

        try:
            chunks, doc_info = process_file_to_chunks(save_path, file_id, user_id)
            vector_manager.add_documents(user_id, chunks)

            return {
                "status": "success",
                "message": f"Successfully indexed '{filename}' ({doc_info['total_chunks']} chunks)",
                "data": doc_info
            }
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Document processing error: {str(e)}")

@router.post("/upload_json")
async def upload_json_endpoint(
    payload: Base64UploadPayload,
    current_user: dict = Depends(get_optional_user)
):
    if not payload.filename or not payload.content_base64:
        raise HTTPException(status_code=400, detail="Filename and content_base64 required.")

    user_id = current_user["user_id"]
    filename = payload.filename
    file_id = f"doc_{hashlib.md5((filename + str(time.time())).encode()).hexdigest()[:10]}"

    user_upload_dir = UPLOAD_DIR / user_id
    user_upload_dir.mkdir(parents=True, exist_ok=True)
    save_path = user_upload_dir / f"{file_id}_{filename}"

    try:
        content = base64.b64decode(payload.content_base64)
        with open(save_path, "wb") as f:
            f.write(content)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to save decoded upload: {str(e)}")

    try:
        chunks, doc_info = process_file_to_chunks(save_path, file_id, user_id)
        vector_manager.add_documents(user_id, chunks)

        return {
            "status": "success",
            "message": f"Successfully indexed '{filename}' ({doc_info['total_chunks']} chunks)",
            "data": doc_info
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Document processing error: {str(e)}")

@router.get("/documents")
async def list_documents_endpoint(current_user: dict = Depends(get_optional_user)):
    user_id = current_user["user_id"]
    summary = vector_manager.get_user_documents_summary(user_id)
    return {
        "status": "success",
        "user_id": user_id,
        "documents": summary
    }

@router.delete("/documents/{file_id}")
async def delete_document_endpoint(
    file_id: str,
    current_user: dict = Depends(get_optional_user)
):
    user_id = current_user["user_id"]
    try:
        vector_manager.delete_document(user_id, file_id)
        return {
            "status": "success",
            "message": f"Document {file_id} removed successfully."
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to delete document: {str(e)}")
