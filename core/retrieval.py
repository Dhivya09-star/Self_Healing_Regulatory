"""
core/retrieval.py — Vector Similarity Search & Context Assembly
===============================================================

BEGINNER NOTE:
  This module answers the question: "Given a user's question,
  which chunks from our documents are most relevant?"
  
  HOW IT WORKS:
  1. Convert the user's question to a vector (embedding)
  2. Find the database chunks whose vectors are most similar
  3. Return those chunks as "context" for the LLM to read
  
  ANALOGY: Imagine a library where every book is labeled with
  a color. Your question gets a color too. The library finds
  books with the same or similar color. That's vector search!
"""

import logging
import time
from typing import List, Dict, Optional, Tuple

from config import TOP_K_RESULTS, SIMILARITY_THRESHOLD
from core.embeddings import embed_text, detect_fda_category
from core.database import similarity_search

logger = logging.getLogger(__name__)


def retrieve_relevant_chunks(
    query: str,
    top_k: int = TOP_K_RESULTS,
    threshold: float = SIMILARITY_THRESHOLD,
) -> Tuple[List[Dict], str, List[float]]:
    """
    Main retrieval function: find the most relevant document chunks for a query.
    
    Args:
        query: The user's question
        top_k: How many chunks to retrieve
        threshold: Minimum similarity (0.0 = all, 1.0 = exact match only)
    
    Returns:
        Tuple of:
          - chunks: List of relevant chunk dicts (with content, source, similarity)
          - category: Auto-detected FDA category
          - scores: Similarity scores for each chunk
    """
    start_time = time.time()
    
    # Step 1: Detect category (for analytics)
    category = detect_fda_category(query)
    logger.info(f"🔍 Query category: {category}")
    
    # Step 2: Convert query to embedding
    logger.info("⏳ Embedding query...")
    query_embedding = embed_text(query)
    
    # Step 3: Search database for similar chunks
    logger.info(f"🗄️ Searching database (top_k={top_k}, threshold={threshold})...")
    chunks = similarity_search(query_embedding, top_k=top_k, threshold=threshold)
    
    elapsed = (time.time() - start_time) * 1000
    logger.info(f"✅ Retrieved {len(chunks)} chunks in {elapsed:.0f}ms")
    
    # Extract similarity scores
    scores = [c.get("similarity", 0.0) for c in chunks]
    
    return chunks, category, scores


def build_context_string(chunks: List[Dict], max_context_length: int = 3000) -> str:
    """
    Assemble retrieved chunks into a single context string for the LLM prompt.
    
    BEGINNER NOTE:
      The LLM reads this context and uses it to answer the question.
      We format it nicely so the LLM can understand the structure.
    
    Args:
        chunks: List of retrieved chunk dicts
        max_context_length: Maximum character length for the context
    
    Returns:
        A formatted string with all relevant chunks
    """
    if not chunks:
        return "No relevant documents found in the database."
    
    context_parts = []
    total_length = 0
    
    for i, chunk in enumerate(chunks):
        # Format each chunk with source information
        source_info = f"[Source: {chunk.get('doc_title', chunk.get('filename', 'Unknown'))} | Page {chunk.get('page_number', '?')} | Similarity: {chunk.get('similarity', 0):.1%}]"
        chunk_text = f"\n--- EXCERPT {i+1} ---\n{source_info}\n{chunk['content']}\n"
        
        # Stop adding chunks if we'd exceed the context limit
        if total_length + len(chunk_text) > max_context_length:
            logger.info(f"ℹ️ Truncated context at {i} chunks to stay within {max_context_length} chars")
            break
        
        context_parts.append(chunk_text)
        total_length += len(chunk_text)
    
    return "\n".join(context_parts)


def get_source_citations(chunks: List[Dict]) -> List[Dict]:
    """
    Format chunks as clean citation objects for display in the UI.
    
    Returns:
        List of citation dicts with title, page, similarity
    """
    citations = []
    seen = set()  # Deduplicate by document
    
    for chunk in chunks:
        doc_key = chunk.get("doc_title", chunk.get("filename", "Unknown"))
        
        if doc_key not in seen:
            seen.add(doc_key)
        
        citations.append({
            "title":      chunk.get("doc_title", chunk.get("filename", "Unknown Document")),
            "filename":   chunk.get("filename", ""),
            "page":       chunk.get("page_number", "?"),
            "category":   chunk.get("category", "General"),
            "similarity": chunk.get("similarity", 0.0),
            "excerpt":    chunk["content"][:200] + "..." if len(chunk["content"]) > 200 else chunk["content"],
        })
    
    return citations
