"""
LangChain Enterprise AI - Pure Terminal CLI Interface
Usage: python cli.py (or python main.py)
"""

import sys
import os
import asyncio
from pathlib import Path

# Configure stdout and stderr for UTF-8 on Windows
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

# Add project root to sys.path
sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))

from app.config import VECTOR_STORE_PATH
from app.document_processor import process_file_to_chunks, sanitize_text
from app.vector_store import get_user_vector_store, vector_manager
from app.hybrid_retriever import hybrid_retriever
from app.memory_manager import memory_manager
from app.rag_chain import generate_rag_response, get_llm

DEFAULT_USER_ID = "default_user"

# ANSI Colors for Rich Terminal Display
class Colors:
    HEADER = '\033[95m'
    BLUE = '\033[94m'
    CYAN = '\033[96m'
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    RED = '\033[91m'
    RESET = '\033[0m'
    BOLD = '\033[1m'
    DIM = '\033[2m'

def print_banner():
    banner = f"""
{Colors.GREEN}{Colors.BOLD}======================================================================
  [AI] LANGCHAIN ENTERPRISE AI TERMINAL INTERFACE (RAG CLI v2.4)
======================================================================{Colors.RESET}
{Colors.CYAN}Commands:{Colors.RESET}
  {Colors.BOLD}/start{Colors.RESET}          - Start / restart fresh AI Agent conversation
  {Colors.BOLD}/upload <path>{Colors.RESET}  - Index PDF, DOCX, or Image file into vector store
  {Colors.BOLD}/docs{Colors.RESET}           - List all indexed documents in current store
  {Colors.BOLD}/search <query>{Colors.RESET} - Perform Hybrid Vector + BM25 keyword search
  {Colors.BOLD}/clear{Colors.RESET}          - Clear active conversation memory
  {Colors.BOLD}/reset_docs{Colors.RESET}     - Delete all stored documents from vector store
  {Colors.BOLD}/status{Colors.RESET}         - View system health, model & vector store status
  {Colors.BOLD}/help{Colors.RESET}           - Show command guide
  {Colors.BOLD}/exit{Colors.RESET}           - Exit terminal CLI
----------------------------------------------------------------------
Type your question directly to chat with your document knowledge base!
"""
    print(banner)

def list_documents(user_id: str):
    store = get_user_vector_store(user_id)
    files = store.get_all_files()
    
    print(f"\n{Colors.BOLD}{Colors.GREEN}[FILES] INDEXED DOCUMENTS ({len(files)}){Colors.RESET}")
    if not files:
        print(f"  {Colors.DIM}No documents indexed yet. Use /upload <file_path> to add documents.{Colors.RESET}\n")
        return

    print(f"{'File ID':<16} {'Filename':<32} {'Chunks':<10} {'OCR':<8}")
    print("-" * 68)
    for f in files:
        ocr_str = "Yes" if f.get("ocr_applied") else "No"
        filename = f.get("filename", "Unknown")
        if len(filename) > 30:
            filename = filename[:27] + "..."
        print(f"{f.get('file_id'):<16} {filename:<32} {f.get('chunks', 0):<10} {ocr_str:<8}")
    print()

def show_status(user_id: str):
    store = get_user_vector_store(user_id)
    files = store.get_all_files()
    total_chunks = sum(f.get("chunks", 0) for f in files)
    _, model_name = get_llm()

    print(f"\n{Colors.BOLD}{Colors.CYAN}[STATUS] SYSTEM DIAGNOSTICS & STATUS{Colors.RESET}")
    print(f"  {Colors.BOLD}User ID:{Colors.RESET}           {user_id}")
    print(f"  {Colors.BOLD}LLM Model:{Colors.RESET}         {model_name}")
    print(f"  {Colors.BOLD}Vector Store:{Colors.RESET}      FAISS Multi-User Store")
    print(f"  {Colors.BOLD}Memory Engine:{Colors.RESET}     In-Memory / Redis Conversation Engine")
    print(f"  {Colors.BOLD}Indexed Files:{Colors.RESET}     {len(files)}")
    print(f"  {Colors.BOLD}Total Chunks:{Colors.RESET}      {total_chunks}")
    print(f"  {Colors.BOLD}Storage Directory:{Colors.RESET} {VECTOR_STORE_PATH}\n")

def perform_search(user_id: str, query: str):
    print(f"\n{Colors.BOLD}{Colors.YELLOW}[SEARCH] RUNNING HYBRID SEARCH (FAISS + BM25):{Colors.RESET} \"{query}\"\n")
    results = hybrid_retriever.search(user_id=user_id, query=query, top_k=3)
    
    if not results:
        print(f"  {Colors.DIM}No matching vector chunks found for query.{Colors.RESET}\n")
        return

    for idx, (doc, score) in enumerate(results, 1):
        filename = doc.metadata.get("source", "Unknown")
        page = doc.metadata.get("page", 1)
        content = sanitize_text(doc.page_content)
        if len(content) > 220:
            content = content[:220] + "..."

        print(f"{Colors.BOLD}{Colors.GREEN}[Match #{idx}]{Colors.RESET} Source: {Colors.CYAN}{filename}{Colors.RESET} (Page {page}) | Relevance Score: {Colors.BOLD}{score:.3f}{Colors.RESET}")
        print(f"  {Colors.DIM}\"{content}\"{Colors.RESET}\n")

def upload_file(user_id: str, file_path_str: str):
    file_path = Path(file_path_str.strip('"\''))
    if not file_path.exists():
        print(f"{Colors.RED}[ERROR] Error: File '{file_path}' does not exist.{Colors.RESET}\n")
        return

    filename = file_path.name
    print(f"\n{Colors.YELLOW}[PROCESSING] Processing and indexing file: {filename}...{Colors.RESET}")

    try:
        import uuid
        file_id = str(uuid.uuid4())[:8]
        chunks, doc_info = process_file_to_chunks(file_path=file_path, file_id=file_id, user_id=user_id)
        store = get_user_vector_store(user_id)
        store.add_documents(chunks)

        print(f"{Colors.GREEN}[OK] File '{filename}' successfully indexed!{Colors.RESET}")
        print(f"   Indexed {Colors.BOLD}{doc_info['total_chunks']}{Colors.RESET} chunks | OCR Status: {Colors.BOLD}{'Yes' if doc_info['ocr_applied'] else 'No'}{Colors.RESET}\n")
    except Exception as e:
        print(f"{Colors.RED}[ERROR] Failed to process file: {str(e)}{Colors.RESET}\n")

async def chat_loop():
    user_id = DEFAULT_USER_ID
    session_id = "cli_session_01"
    
    print_banner()

    while True:
        try:
            user_input = input(f"{Colors.BOLD}{Colors.GREEN}[User]>{Colors.RESET} ").strip()
        except (KeyboardInterrupt, EOFError):
            print(f"\n{Colors.CYAN}Goodbye! Exiting LangChain Terminal CLI.{Colors.RESET}")
            break

        if not user_input:
            continue

        cmd_lower = user_input.lower()

        # Command Dispatcher
        if cmd_lower in ["/exit", "/quit", "exit", "quit"]:
            print(f"\n{Colors.CYAN}Goodbye! Exiting LangChain Terminal CLI.{Colors.RESET}")
            break
        elif cmd_lower == "/help":
            print_banner()
            continue
        elif cmd_lower == "/docs":
            list_documents(user_id)
            continue
        elif cmd_lower == "/status":
            show_status(user_id)
            continue
        elif cmd_lower.startswith(("/start", "/agent")):
            memory_manager.clear_history(user_id, session_id)
            print(f"\n{Colors.BOLD}{Colors.GREEN}[AGENT STARTED] Fresh AI Agent Conversation Initialized!{Colors.RESET}")
            print(f"{Colors.CYAN}Ready to help you with Document Q&A, Hybrid Search, and Workspace Tasks.{Colors.RESET}\n")
            
            # Extract question if provided after /start
            parts = user_input.split(maxsplit=1)
            if len(parts) > 1:
                user_input = parts[1]
            else:
                continue
        elif cmd_lower.startswith("/clear"):
            memory_manager.clear_history(user_id, session_id)
            print(f"\n{Colors.GREEN}[CLEARED] Conversation memory cleared.{Colors.RESET}\n")
            
            parts = user_input.split(maxsplit=1)
            if len(parts) > 1:
                user_input = parts[1]
            else:
                continue
        elif cmd_lower in ["/reset_docs", "/cleardocs"]:
            vector_manager.clear_user_documents(user_id)
            print(f"\n{Colors.GREEN}[CLEARED] All stored documents deleted from vector store.{Colors.RESET}\n")
            continue
        elif cmd_lower.startswith("/upload"):
            parts = user_input.split(maxsplit=1)
            if len(parts) < 2:
                print(f"{Colors.RED}Usage: /upload <file_path>{Colors.RESET}\n")
            else:
                upload_file(user_id, parts[1])
            continue
        elif cmd_lower.startswith("/search"):
            parts = user_input.split(maxsplit=1)
            if len(parts) < 2:
                print(f"{Colors.RED}Usage: /search <query_text>{Colors.RESET}\n")
            else:
                perform_search(user_id, parts[1])
            continue

        # AI Chat Response
        print(f"\n{Colors.BOLD}{Colors.CYAN}[LangChain AI]>{Colors.RESET} Thinking...")
        try:
            res = await generate_rag_response(user_id=user_id, session_id=session_id, query=user_input)
            reply = res.get("reply", "")
            citations = res.get("citations", [])

            print(f"\n{Colors.BOLD}{Colors.CYAN}[LangChain AI]>{Colors.RESET}")
            print(reply)

            if citations:
                source_items = []
                seen = set()
                for cite in citations:
                    item = f"{cite['source']} (Page {cite['page']})"
                    if item not in seen:
                        seen.add(item)
                        source_items.append(item)
                
                print(f"\n{Colors.DIM}[Sources: {', '.join(source_items)}]{Colors.RESET}\n")
            else:
                print()

        except Exception as err:
            print(f"{Colors.RED}[ERROR] Error generating AI response: {str(err)}{Colors.RESET}\n")

def main():
    asyncio.run(chat_loop())

if __name__ == "__main__":
    main()
