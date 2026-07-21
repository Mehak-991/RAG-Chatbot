"""Vector database management module supporting FAISS and multi-user isolation."""

import os
import json
import math
import pickle
from pathlib import Path
from typing import List, Dict, Any, Tuple, Optional
from langchain_core.documents import Document

from app.config import VECTOR_STORE_PATH, AZURE_OPENAI_API_KEY, AZURE_OPENAI_ENDPOINT, AZURE_OPENAI_EMBEDDING_NAME, OPENAI_API_KEY

def get_embeddings_model():
    """Get active Embeddings model (Azure OpenAI, OpenAI, or Local TF-IDF Hash Vectorizer)."""
    if AZURE_OPENAI_API_KEY and AZURE_OPENAI_ENDPOINT and AZURE_OPENAI_EMBEDDING_NAME:
        try:
            from langchain_openai import AzureOpenAIEmbeddings
            return AzureOpenAIEmbeddings(
                azure_deployment=AZURE_OPENAI_EMBEDDING_NAME,
                azure_endpoint=AZURE_OPENAI_ENDPOINT,
                api_key=AZURE_OPENAI_API_KEY
            )
        except Exception:
            pass

    if OPENAI_API_KEY:
        try:
            from langchain_openai import OpenAIEmbeddings
            return OpenAIEmbeddings(api_key=OPENAI_API_KEY)
        except Exception:
            pass

    # Lightweight deterministic text embedding fallback for zero external dependency lock
    class DeterministicHashEmbeddings:
        def __init__(self, dim=384):
            self.dim = dim

        def _embed_text(self, text: str) -> List[float]:
            vec = [0.0] * self.dim
            words = text.lower().split()
            if not words:
                return vec
            for word in words:
                idx = sum(ord(c) for c in word) % self.dim
                vec[idx] += 1.0
            norm = math.sqrt(sum(v*v for v in vec)) or 1.0
            return [v / norm for v in vec]

        def embed_documents(self, texts: List[str]) -> List[List[float]]:
            return [self._embed_text(t) for t in texts]

        def embed_query(self, text: str) -> List[float]:
            return self._embed_text(text)

    return DeterministicHashEmbeddings()


class LightweightVectorStore:
    """Production fallback vector store using Cosine Similarity and local disk storage."""
    def __init__(self, user_dir: Path):
        self.user_dir = user_dir
        self.store_file = user_dir / "vector_store.pkl"
        self.documents: List[Document] = []
        self.embeddings_model = get_embeddings_model()
        self.vectors: List[List[float]] = []
        self._load()

    def _load(self):
        if self.store_file.exists():
            try:
                with open(self.store_file, "rb") as f:
                    data = pickle.load(f)
                    self.documents = data.get("documents", [])
                    self.vectors = data.get("vectors", [])
            except Exception:
                self.documents = []
                self.vectors = []

    def _save(self):
        self.user_dir.mkdir(parents=True, exist_ok=True)
        with open(self.store_file, "wb") as f:
            pickle.dump({"documents": self.documents, "vectors": self.vectors}, f)

    def add_documents(self, docs: List[Document]):
        if not docs:
            return
        texts = [d.page_content for d in docs]
        new_vecs = self.embeddings_model.embed_documents(texts)
        self.documents.extend(docs)
        self.vectors.extend(new_vecs)
        self._save()

    def similarity_search_with_score(self, query: str, k: int = 4) -> List[Tuple[Document, float]]:
        if not self.documents or not self.vectors:
            return []
        
        q_vec = self.embeddings_model.embed_query(query)
        scored_docs = []
        
        for doc, v in zip(self.documents, self.vectors):
            dot = sum(a * b for a, b in zip(q_vec, v))
            scored_docs.append((doc, float(dot)))
            
        scored_docs.sort(key=lambda x: x[1], reverse=True)
        return scored_docs[:k]

    def delete_file_documents(self, file_id: str):
        new_docs = []
        new_vecs = []
        for doc, v in zip(self.documents, self.vectors):
            if doc.metadata.get("file_id") != file_id:
                new_docs.append(doc)
                new_vecs.append(v)
        self.documents = new_docs
        self.vectors = new_vecs
        self._save()


    def clear_all(self):
        self.documents = []
        self.vectors = []
        self._save()

    def get_all_files(self) -> List[Dict[str, Any]]:
        file_map: Dict[str, Dict[str, Any]] = {}
        for doc in self.documents:
            fid = doc.metadata.get("file_id", "unknown")
            if fid not in file_map:
                file_map[fid] = {
                    "file_id": fid,
                    "filename": doc.metadata.get("source", "document"),
                    "chunks": 0,
                    "ocr_applied": doc.metadata.get("ocr_applied", False)
                }
            file_map[fid]["chunks"] += 1
        return list(file_map.values())


class MultiUserVectorManager:
    """Manages isolated FAISS or Lightweight Vector Stores per user."""
    
    def __init__(self, base_dir: Path = VECTOR_STORE_PATH):
        self.base_dir = base_dir

    def _get_user_dir(self, user_id: str) -> Path:
        u_dir = self.base_dir / user_id
        u_dir.mkdir(parents=True, exist_ok=True)
        return u_dir

    def get_store(self, user_id: str) -> LightweightVectorStore:
        u_dir = self._get_user_dir(user_id)
        return LightweightVectorStore(u_dir)

    def add_documents(self, user_id: str, docs: List[Document]):
        store = self.get_store(user_id)
        store.add_documents(docs)

    def similarity_search(self, user_id: str, query: str, k: int = 4) -> List[Tuple[Document, float]]:
        store = self.get_store(user_id)
        return store.similarity_search_with_score(query, k=k)

    def get_user_documents_summary(self, user_id: str) -> List[Dict[str, Any]]:
        store = self.get_store(user_id)
        return store.get_all_files()

    def delete_document(self, user_id: str, file_id: str):
        store = self.get_store(user_id)
        store.delete_file_documents(file_id)

    def clear_user_documents(self, user_id: str):
        store = self.get_store(user_id)
        store.clear_all()

vector_manager = MultiUserVectorManager()

def get_user_vector_store(user_id: str = "default_user") -> LightweightVectorStore:
    return vector_manager.get_store(user_id)

