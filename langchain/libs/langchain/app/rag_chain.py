"""LangChain RAG Chain supporting Azure OpenAI, Groq, Hybrid Retrieval, and Structured Citations."""

from typing import List, Dict, Any, Optional
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
from langchain_groq import ChatGroq

from app.config import (
    GROQ_API_KEY, GROQ_MODEL,
    AZURE_OPENAI_API_KEY, AZURE_OPENAI_ENDPOINT, AZURE_OPENAI_DEPLOYMENT_NAME, AZURE_OPENAI_API_VERSION,
    OPENAI_API_KEY
)
from app.document_processor import sanitize_text
from app.hybrid_retriever import hybrid_retriever
from app.memory_manager import memory_manager

def get_llm():
    """Get active LLM instance based on environment configuration."""
    # 1. Try Azure OpenAI if fully configured
    if AZURE_OPENAI_API_KEY and AZURE_OPENAI_ENDPOINT and AZURE_OPENAI_DEPLOYMENT_NAME:
        try:
            from langchain_openai import AzureChatOpenAI
            return AzureChatOpenAI(
                azure_deployment=AZURE_OPENAI_DEPLOYMENT_NAME,
                azure_endpoint=AZURE_OPENAI_ENDPOINT,
                api_key=AZURE_OPENAI_API_KEY,
                api_version=AZURE_OPENAI_API_VERSION,
                temperature=0.7
            ), "Azure OpenAI"
        except Exception:
            pass

    # 2. Try Standard OpenAI if key is present
    if OPENAI_API_KEY:
        try:
            from langchain_openai import ChatOpenAI
            return ChatOpenAI(model="gpt-4o-mini", api_key=OPENAI_API_KEY, temperature=0.7), "OpenAI gpt-4o-mini"
        except Exception:
            pass

    # 3. Default to ChatGroq
    return ChatGroq(
        api_key=GROQ_API_KEY,
        model=GROQ_MODEL,
        temperature=0.7
    ), f"Groq ({GROQ_MODEL})"


SYSTEM_PROMPT = (
    "You are a friendly, helpful, and intelligent AI Workspace Assistant. "
    "Respond in a warm, natural, human-like, and conversational tone. "
    "For casual greetings (such as 'hi', 'hello', 'how are you'), reply warmly and conversationally without listing robotic system disclaimers or technical specs. "
    "When context documents are provided, answer accurately using the context. "
    "Format your responses cleanly with markdown."
)

async def generate_rag_response(
    user_id: str,
    session_id: str,
    query: str,
    history_payload: Optional[List[Dict[str, str]]] = None
) -> Dict[str, Any]:
    """Execute LangChain RAG pipeline with hybrid search and citations."""
    llm, provider_name = get_llm()

    # 1. Retrieve hybrid context documents from user's vector store
    retrieved_docs_with_scores = hybrid_retriever.get_relevant_documents(user_id, query, k=4)
    
    # Format context string and construct citation structures
    context_blocks = []
    citations = []
    for idx, (doc, score) in enumerate(retrieved_docs_with_scores):
        source = doc.metadata.get("source", "Document")
        page = doc.metadata.get("page", 1)
        chunk_id = doc.metadata.get("chunk_id", idx)
        ocr_applied = doc.metadata.get("ocr_applied", False)

        clean_content = sanitize_text(doc.page_content)
        if not clean_content:
            continue

        context_blocks.append(f"[Ref {idx+1} | Source: {source} (Page {page})]\n{clean_content}")

        citations.append({
            "citation_id": idx + 1,
            "source": source,
            "page": page,
            "chunk_id": chunk_id,
            "content": clean_content[:300] + "..." if len(clean_content) > 300 else clean_content,
            "score": round(score, 3),
            "ocr_applied": ocr_applied
        })

    # 2. Build Chat Messages History
    messages = [SystemMessage(content=SYSTEM_PROMPT)]

    # Fetch stored memory history from MemoryManager
    past_memory = memory_manager.get_history(user_id, session_id, limit=10)
    for m in past_memory:
        if m["role"] == "user":
            messages.append(HumanMessage(content=m["content"]))
        elif m["role"] == "assistant":
            messages.append(AIMessage(content=m["content"]))

    # Add client-provided history if present and memory was empty
    if not past_memory and history_payload:
        for m in history_payload:
            role = m.get("role")
            content = m.get("content", "")
            if role == "user":
                messages.append(HumanMessage(content=content))
            elif role == "assistant":
                messages.append(AIMessage(content=content))

    # 3. Construct Augmented User Prompt with Document Context
    if context_blocks:
        formatted_context = "\n\n".join(context_blocks)
        user_content = (
            f"Question: {query}\n\n"
            f"Context:\n{formatted_context}\n\n"
            f"Answer the question using the context above."
        )
    else:
        user_content = query

    messages.append(HumanMessage(content=user_content))

    # 4. Invoke LLM asynchronously
    response = await llm.ainvoke(messages)
    reply_text = response.content

    # 5. Persist turn in Memory Manager
    memory_manager.add_message(user_id, session_id, "user", query)
    memory_manager.add_message(user_id, session_id, "assistant", reply_text)

    return {
        "status": "success",
        "reply": reply_text,
        "citations": citations if context_blocks else [],
        "provider": provider_name,
        "session_id": session_id
    }
