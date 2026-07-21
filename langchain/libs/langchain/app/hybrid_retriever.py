"""Hybrid Search retriever combining Dense Vector Search and Sparse BM25 Keyword Search with Reciprocal Rank Fusion (RRF)."""

import math
import re
from typing import List, Dict, Tuple, Any
from langchain_core.documents import Document
from app.vector_store import vector_manager

class BM25Retriever:
    """Lightweight pure-python BM25 keyword retriever."""
    def __init__(self, k1: float = 1.5, b: float = 0.75):
        self.k1 = k1
        self.b = b

    def _tokenize(self, text: str) -> List[str]:
        return re.findall(r"\w+", text.lower())

    def search(self, documents: List[Document], query: str, top_k: int = 4) -> List[Tuple[Document, float]]:
        if not documents:
            return []
            
        q_tokens = self._tokenize(query)
        if not q_tokens:
            return []

        doc_tokens = [self._tokenize(d.page_content) for d in documents]
        N = len(documents)
        avgdl = sum(len(d) for d in doc_tokens) / N if N > 0 else 1.0

        # Calculate Document Frequencies
        df: Dict[str, int] = {}
        for tokens in doc_tokens:
            for token in set(tokens):
                df[token] = df.get(token, 0) + 1

        # Calculate BM25 scores
        scores: List[Tuple[Document, float]] = []
        for idx, (doc, tokens) in enumerate(zip(documents, doc_tokens)):
            doc_len = len(tokens)
            score = 0.0
            tf_map: Dict[str, int] = {}
            for t in tokens:
                tf_map[t] = tf_map.get(t, 0) + 1

            for q_term in q_tokens:
                if q_term in tf_map:
                    doc_freq = df.get(q_term, 0)
                    idf = math.log((N - doc_freq + 0.5) / (doc_freq + 0.5) + 1.0)
                    tf = tf_map[q_term]
                    numerator = tf * (self.k1 + 1)
                    denominator = tf + self.k1 * (1 - self.b + self.b * (doc_len / avgdl))
                    score += idf * (numerator / denominator)

            if score > 0:
                scores.append((doc, score))

        scores.sort(key=lambda x: x[1], reverse=True)
        return scores[:top_k]


class HybridRetriever:
    """Hybrid Retriever leveraging Reciprocal Rank Fusion (RRF) across Vector & BM25 search."""
    def __init__(self, rrf_k: int = 60):
        self.rrf_k = rrf_k
        self.bm25 = BM25Retriever()

    def get_relevant_documents(self, user_id: str, query: str, k: int = 4) -> List[Tuple[Document, float]]:
        # 1. Get Dense Vector Store Search Results
        store = vector_manager.get_store(user_id)
        dense_results = store.similarity_search_with_score(query, k=k*2)

        # 2. Get Sparse BM25 Keyword Search Results
        bm25_results = self.bm25.search(store.documents, query, top_k=k*2)

        # 3. Apply Reciprocal Rank Fusion (RRF)
        rrf_scores: Dict[str, float] = {}
        doc_lookup: Dict[str, Document] = {}

        # Process Dense Ranks
        for rank, (doc, score) in enumerate(dense_results):
            doc_key = f"{doc.metadata.get('file_id')}_{doc.metadata.get('chunk_id', rank)}_{hash(doc.page_content)}"
            doc_lookup[doc_key] = doc
            rrf_scores[doc_key] = rrf_scores.get(doc_key, 0.0) + (1.0 / (self.rrf_k + rank + 1))

        # Process BM25 Ranks
        for rank, (doc, score) in enumerate(bm25_results):
            doc_key = f"{doc.metadata.get('file_id')}_{doc.metadata.get('chunk_id', rank)}_{hash(doc.page_content)}"
            doc_lookup[doc_key] = doc
            rrf_scores[doc_key] = rrf_scores.get(doc_key, 0.0) + (1.0 / (self.rrf_k + rank + 1))

        # Sort combined results by RRF score
        sorted_keys = sorted(rrf_scores.keys(), key=lambda k_: rrf_scores[k_], reverse=True)
        
        final_results: List[Tuple[Document, float]] = []
        for key in sorted_keys[:k]:
            doc = doc_lookup[key]
            norm_score = rrf_scores[key]
            final_results.append((doc, norm_score))

        return final_results

    def search(self, user_id: str, query: str, top_k: int = 4) -> List[Tuple[Document, float]]:
        return self.get_relevant_documents(user_id=user_id, query=query, k=top_k)

hybrid_retriever = HybridRetriever()
