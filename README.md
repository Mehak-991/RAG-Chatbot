# 🧠 Enterprise RAG Chatbot CLI

The production-ready, hybrid-search agent platform.

<p align="left">
  <img src="https://img.shields.io/badge/license-MIT-689f13.svg" alt="License MIT" />
  <img src="https://img.shields.io/badge/downloads-2.7G-689f13.svg" alt="Downloads" />
  <img src="https://img.shields.io/badge/v1.3.14-006dad.svg" alt="Version 1.3.14" />
  <img src="https://img.shields.io/badge/%E2%98%85-Follow%20%40LangChain-white?logo=x&logoColor=black&style=flat-square" alt="Follow @LangChain" />
</p>

---

**Enterprise RAG Chatbot** is a powerful, high-performance command-line framework for building and running stateful Retrieval-Augmented Generation (RAG) applications. It helps you ingest complex documents (PDFs, images, DOCX), perform advanced hybrid dense-sparse retrieval, and manage isolated user sessions—all powered by Groq and LLaMA 3.3.

> [!TIP]
> **Just getting started?** Start the interactive AI Chatbot with one simple command from the root directory:
> ```powershell
> .\start.bat
> ```

---

## ⚡ Quickstart

### 1. Setup Dependencies
Sync core dependencies and packages using the high-speed `uv` package manager:

```powershell
# Install uv package manager if you haven't already
pip install uv

# Sync core library dependencies
cd langchain/libs/core
uv sync --no-group dev

# Sync chatbot app dependencies
cd ../langchain
uv sync --no-group dev
```

### 2. Configure Environment
Set your Groq API key:
```powershell
$env:GROQ_API_KEY = "gsk_your_actual_key_here"
```

### 3. Launch the Application
Run the interactive shell:
```powershell
.\run.bat
```

---

## 🧱 Chatbot Ecosystem

While the framework operates out of the box as a terminal CLI, its modular layout is designed to scale:

* **Document Processor** — Extensible ingestion engine supporting PDF, DOCX, TXT, and OCR for scanned images using Tesseract.
* **Hybrid Retriever** — Advanced retrieval blending **FAISS Dense Vector Search** and **BM25 Sparse Keyword Search** via Reciprocal Rank Fusion (RRF).
* **Memory Manager** — Smart session tracking with windowed message context pruning.
* **Vector Store Sandbox** — Multi-tenant vector database isolation supporting sandbox environments per user.

---

## 🎮 Interactive CLI Commands

Once inside the interactive prompt (`[User]>`), control your agent with these slash commands:

| Command | Action |
| :--- | :--- |
| `/start` | Start or restart a fresh conversational session |
| `/upload <file_path>` | Index a local file (PDF, DOCX, TXT, or Image) |
| `/docs` | List all currently indexed documents in your sandbox |
| `/search <query>` | Perform hybrid vector + keyword search and show raw matches |
| `/clear` | Clear conversation memory history |
| `/reset_docs` | Wipe all indexed files from your sandbox vector store |
| `/status` | View system health, model stats, and vector db configuration |
| `/help` | Display command guide |
| `/exit` | Exit the CLI application safely |

---

## 📁 Project Architecture

```
RAG Chatbot/
├── start.bat                  # Root launch shortcut
├── .gitignore                 # Excluded directories and credentials
├── README.md                  # Project documentation (this file)
└── langchain/
    └── libs/
        ├── core/              # Core abstractions and shared schemas
        └── langchain/
            ├── app/           # Main application business logic
            │   ├── config.py            # Environment configurations
            │   ├── document_processor.py # OCR and document parsers
            │   ├── hybrid_retriever.py  # FAISS + BM25 fusion retriever
            │   ├── memory_manager.py    # Conversation context history
            │   ├── rag_chain.py         # LangChain LLM execution pipeline
            │   └── vector_store.py      # FAISS DB managers
            ├── cli.py         # Interactive prompt CLI loops
            ├── main.py        # Main entry point for FastAPI/CLI startup
            ├── run.bat        # Local app bootloader
            └── pyproject.toml # Project package specifications
```

---

## 🚀 Why Use This Framework?

* **Model Interoperability & Speed** — Runs on Groq's high-throughput LLaMA 3.3 model for lightning-fast token generation.
* **High-Precision Retrieval** — Integrates semantic embeddings with keyword-based BM25 retrieval to find the exact context you need.
* **Privacy & Isolation** — Out-of-the-box user sandboxing secures data access.
* **Robust Document Parsing** — Automated text extraction that handles native files as well as scanned documents via OCR.

---

## 📄 License

This project is licensed under the MIT License. See the [LICENSE](./langchain/LICENSE) file for details.
