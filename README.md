# 🧠 LangChain Enterprise AI - RAG Chatbot

An advanced, production-ready **Retrieval-Augmented Generation (RAG) AI Chatbot CLI** built on LangChain, Groq (LLaMA 3.3), FAISS, and BM25 Hybrid Search.

---

## ⚡ Quick Start

Start the interactive AI Chatbot with one simple command:

### From Root Directory (`Chatbot`):
```powershell
.\start.bat
```

### From Project Directory (`langchain\libs\langchain`):
```powershell
.\run.bat
```

---

## 🛠️ Setup & Installation

If running for the first time:

```powershell
# 1. Install uv package manager
pip install uv

# 2. Sync core dependencies
cd libs/core
uv sync --no-group dev

# 3. Sync chatbot dependencies
cd ../langchain
uv sync --no-group dev

# 4. Set Groq API Key (FREE from https://console.groq.com/keys)
$env:GROQ_API_KEY = "gsk_your_key_here"

# 5. Launch Application
.\run.bat
---

## 🌟 Key Features

- **🤖 LLM Integration**: Powered by Groq + LLaMA 3.3 70B (Fast & High Intelligence).
- **🔍 Hybrid Retrieval Engine**: Combines **FAISS Dense Vector Search** with **BM25 Sparse Keyword Search** (RRF Fusion).
- **📄 Multimodal Document Processing**: Supports PDF, DOCX, TXT, and OCR for scanned images using Tesseract.
- **🔒 Multi-User Isolation**: Isolated vector store sandboxes per user.
- **💬 Natural Conversation Memory**: Smart session memory with automatic context management.
- **⚡ Fast Startup**: High-speed dependency management via `uv`.

---

## 🎮 Terminal Commands Menu

Inside the interactive prompt (`[User]>`), you can run the following slash commands:

| Command | Description |
| :--- | :--- |
| `/start` | Start / restart a fresh AI Agent conversation |
| `/upload <file_path>` | Index PDF, DOCX, or Image file into vector store |
| `/docs` | List all indexed documents in current store |
| `/search <query>` | Perform Hybrid Vector + BM25 keyword search |
| `/clear` | Clear active conversation memory |
| `/reset_docs` | Delete all stored documents from vector store |
| `/status` | View system health, model & vector store status |
| `/help` | Display command guide |
| `/exit` | Exit terminal CLI |

---

## 📁 Project Structure

```
Chatbot/
├── start.bat                  # Root launch shortcut
└── langchain/
    └── libs/
        └── langchain/
            ├── app/           # Core Application Logic
            │   ├── config.py
            │   ├── document_processor.py
            │   ├── hybrid_retriever.py
            │   ├── memory_manager.py
            │   ├── rag_chain.py
            │   └── vector_store.py
            ├── cli.py         # Terminal CLI Interface
            ├── main.py        # Application Entry Point
            ├── run.bat        # Direct Launch Shortcut
            └── pyproject.toml # Dependencies Config
```

---

## 📄 License
MIT License - see [LICENSE](./LICENSE) for details.
