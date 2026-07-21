"""Memory manager supporting Redis caching and session memory with local fallback."""

import json
import time
from typing import List, Dict, Any
from app.config import REDIS_URL, DATA_DIR

SESSIONS_FILE = DATA_DIR / "sessions.json"

class MemoryManager:
    """Manages chat history and session caching using Redis or Local Disk persistence."""
    
    def __init__(self):
        self.redis_client = None
        self._init_redis()
        self.local_sessions: Dict[str, List[Dict[str, Any]]] = self._load_local_sessions()

    def _init_redis(self):
        if REDIS_URL:
            try:
                import redis
                client = redis.from_url(REDIS_URL, decode_responses=True, socket_timeout=1.0)
                client.ping()
                self.redis_client = client
            except Exception:
                self.redis_client = None

    def _load_local_sessions(self) -> Dict[str, List[Dict[str, Any]]]:
        if SESSIONS_FILE.exists():
            try:
                with open(SESSIONS_FILE, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                return {}
        return {}

    def _save_local_sessions(self):
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        with open(SESSIONS_FILE, "w", encoding="utf-8") as f:
            json.dump(self.local_sessions, f, indent=2)

    def _get_key(self, user_id: str, session_id: str) -> str:
        return f"session:{user_id}:{session_id}"

    def add_message(self, user_id: str, session_id: str, role: str, content: str):
        msg = {
            "role": role,
            "content": content,
            "timestamp": time.time()
        }
        key = self._get_key(user_id, session_id)

        if self.redis_client:
            try:
                self.redis_client.rpush(key, json.dumps(msg))
                self.redis_client.expire(key, 86400 * 7) # 7 days retention
                return
            except Exception:
                pass

        if key not in self.local_sessions:
            self.local_sessions[key] = []
        self.local_sessions[key].append(msg)
        self._save_local_sessions()

    def get_history(self, user_id: str, session_id: str, limit: int = 20) -> List[Dict[str, Any]]:
        key = self._get_key(user_id, session_id)

        if self.redis_client:
            try:
                items = self.redis_client.lrange(key, -limit, -1)
                return [json.loads(item) for item in items]
            except Exception:
                pass

        history = self.local_sessions.get(key, [])
        return history[-limit:]

    def clear_history(self, user_id: str, session_id: str):
        key = self._get_key(user_id, session_id)

        if self.redis_client:
            try:
                self.redis_client.delete(key)
            except Exception:
                pass

        if key in self.local_sessions:
            del self.local_sessions[key]
            self._save_local_sessions()

    def get_backend_status() -> str:
        return "Redis Engine (Connected)" if self.redis_client else "In-Memory Session Engine"

memory_manager = MemoryManager()
