# 🦜️🔗 LangChain Enterprise AI Chatbot CLI

Interactive RAG Terminal Application built with LangChain, Groq, FAISS, and BM25.

## 🚀 Quick Launch

```powershell
.\run.bat
```

Or manually:
```powershell
uv run --no-group dev python main.py
```

## 🎮 Slash Commands

- `/start` — Start/restart fresh AI Agent conversation
- `/upload <file_path>` — Index document (PDF/DOCX/TXT/Images)
- `/docs` — List indexed documents
- `/search <query>` — Run Hybrid Vector + BM25 search
- `/clear` — Clear chat session memory
- `/reset_docs` — Delete all stored documents
- `/status` — View system diagnostic status
- `/help` — Show command guide
- `/exit` — Exit CLI
