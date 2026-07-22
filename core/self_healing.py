"""
core/self_healing.py — Self-Healing Feedback Loop
===================================================

BEGINNER NOTE:
  "Self-healing" is the most impressive feature of this system!
  
  HOW IT WORKS:
  1. User asks a question → system gives an answer
  2. User clicks 👎 (bad answer)
  3. Self-healing system kicks in:
     a. DIAGNOSE: Why was the answer bad? 
        - Low similarity scores (context wasn't relevant)?
        - Context existed but answer was vague?
     b. REMEDY: Try to fix it:
        - If low similarity → re-query with expanded/rephrased query
        - If vague → re-generate with stricter prompt
        - Always → add more specific context
  4. Present improved answer to user
  5. Log the improvement to healing_log table
  
  WHY THIS IS IMPRESSIVE:
  Traditional AI systems give you the same bad answer every time.
  Self-healing systems LEARN from negative feedback and improve!
  
  ANALOGY: Like a student who gets a test question wrong,
  studies harder, then re-takes the question and gets it right.
"""

import logging
import re
from typing import List, Dict, Optional, Tuple

from config import TOP_K_RESULTS, SIMILARITY_THRESHOLD
from core.embeddings import embed_text, detect_fda_category
from core.database import similarity_search, save_improved_answer, get_analytics_summary
from core.retrieval import build_context_string, get_source_citations
from core.generation import generate_answer

logger = logging.getLogger(__name__)


# ─────────────────────────────────────────────────────────────────────────────
# Diagnosis Functions
# ─────────────────────────────────────────────────────────────────────────────

def diagnose_answer_quality(
    query: str,
    original_answer: str,
    similarity_scores: List[float],
    chunks: List[Dict],
) -> Dict:
    """
    Analyze WHY an answer was poor and determine the healing strategy.
    
    Args:
        query: Original user question
        original_answer: The answer the user rated negatively
        similarity_scores: Similarity scores of retrieved chunks
        chunks: The retrieved chunks that were used
    
    Returns:
        Diagnosis dict with: issue, strategy, severity
    """
    issues = []
    strategies = []
    
    # ── Issue 1: Low similarity scores ─────────────────────────────────────
    avg_similarity = sum(similarity_scores) / len(similarity_scores) if similarity_scores else 0
    max_similarity = max(similarity_scores) if similarity_scores else 0
    
    if max_similarity < 0.5:
        issues.append("LOW_SIMILARITY")
        strategies.append("expand_query")  # Try broader search terms
    
    if avg_similarity < 0.4:
        issues.append("IRRELEVANT_CONTEXT")
        strategies.append("lower_threshold")  # Retrieve more chunks
    
    # ── Issue 2: Very few chunks retrieved ─────────────────────────────────
    if len(chunks) < 2:
        issues.append("FEW_CHUNKS")
        strategies.append("expand_retrieval")  # Get more chunks
    
    # ── Issue 3: Answer is too short or vague ──────────────────────────────
    if len(original_answer.split()) < 50:
        issues.append("VAGUE_ANSWER")
        strategies.append("force_detail")  # Ask for more specific answer
    
    # ── Issue 4: Answer contains uncertainty markers ────────────────────────
    uncertainty_phrases = ["i don't know", "unclear", "not sure", "cannot determine",
                          "no relevant", "not found", "insufficient"]
    answer_lower = original_answer.lower()
    if any(phrase in answer_lower for phrase in uncertainty_phrases):
        issues.append("INSUFFICIENT_KNOWLEDGE")
        strategies.append("semantic_expansion")
    
    # ── Severity assessment ─────────────────────────────────────────────────
    severity = "low"
    if len(issues) >= 2:
        severity = "medium"
    if len(issues) >= 3 or "LOW_SIMILARITY" in issues:
        severity = "high"
    
    diagnosis = {
        "issues": issues,
        "strategies": strategies if strategies else ["force_detail"],
        "severity": severity,
        "avg_similarity": avg_similarity,
        "max_similarity": max_similarity,
        "chunk_count": len(chunks),
        "explanation": _explain_issues(issues, avg_similarity),
    }
    
    logger.info(f"🔬 Diagnosis: {issues} (severity={severity}, avg_sim={avg_similarity:.3f})")
    return diagnosis


def _explain_issues(issues: List[str], avg_sim: float) -> str:
    """Generate a human-readable explanation of the diagnosis."""
    explanations = {
        "LOW_SIMILARITY": f"Retrieved chunks had low relevance (avg similarity: {avg_sim:.1%})",
        "IRRELEVANT_CONTEXT": "The context may not contain information about this query",
        "FEW_CHUNKS": "Not enough relevant passages were found",
        "VAGUE_ANSWER": "The generated answer lacked specific details",
        "INSUFFICIENT_KNOWLEDGE": "The knowledge base may need more documents on this topic",
    }
    
    if not issues:
        return "Answer generation quality issue detected"
    
    return "; ".join(explanations.get(i, i) for i in issues)


# ─────────────────────────────────────────────────────────────────────────────
# Query Expansion
# ─────────────────────────────────────────────────────────────────────────────

def expand_query(original_query: str) -> List[str]:
    """
    Generate alternative phrasings of the query to improve retrieval.
    
    BEGINNER NOTE:
      If "What is 510k?" doesn't find good results, maybe
      "premarket notification clearance process" will!
      This is called "query expansion" or "query rewriting".
    
    Returns a list of alternative queries to try.
    """
    query_lower = original_query.lower()
    expanded = [original_query]  # Always include original
    
    # Domain-specific expansions for FDA queries
    expansions_map = {
        "510k":         ["510(k) premarket notification clearance", "substantial equivalence predicate device"],
        "510(k)":       ["510(k) premarket notification clearance", "substantial equivalence"],
        "pma":          ["premarket approval class III medical device clinical evidence safety effectiveness"],
        "gmp":          ["good manufacturing practice 21 CFR 820 quality system regulation"],
        "qsr":          ["quality system regulation 21 CFR Part 820 GMP requirements"],
        "fda approval": ["FDA clearance authorization marketing medical device drug"],
        "timeline":     ["FDA review time duration days months approval clearance"],
        "capa":         ["corrective preventive action nonconformance investigation root cause"],
        "ide":          ["investigational device exemption clinical study protocol IRB"],
        "nda":          ["new drug application clinical trial safety efficacy"],
    }
    
    for keyword, alternatives in expansions_map.items():
        if keyword in query_lower:
            expanded.extend(alternatives[:2])  # Add up to 2 alternatives
    
    # If no specific expansion found, try semantic variations
    if len(expanded) == 1:
        # Add "FDA" prefix if not already present
        if "fda" not in query_lower:
            expanded.append("FDA " + original_query)
        # Add "requirements" if it's a "what is" question
        if original_query.lower().startswith("what is"):
            expanded.append(original_query.replace("What is", "requirements for").replace("what is", "requirements for"))
    
    logger.info(f"🔄 Expanded query into {len(expanded)} variants")
    return expanded[:4]  # Return max 4 variants


# ─────────────────────────────────────────────────────────────────────────────
# Self-Healing Main Function
# ─────────────────────────────────────────────────────────────────────────────

def heal_answer(
    query_id: int,
    query: str,
    original_answer: str,
    original_chunks: List[Dict],
    similarity_scores: List[float],
) -> Dict:
    """
    MAIN SELF-HEALING FUNCTION.
    
    Given a query that got negative feedback, try to generate a better answer.
    
    Args:
        query_id: Database ID of the original query
        query: The user's original question
        original_answer: The answer that was rated poorly
        original_chunks: The chunks that were originally retrieved
        similarity_scores: Similarity scores from the original retrieval
    
    Returns:
        Dict with: improved_answer, improvement_reason, success
    """
    logger.info(f"🔧 Starting self-healing for query_id={query_id}: '{query[:50]}...'")
    
    # Step 1: Diagnose what went wrong
    diagnosis = diagnose_answer_quality(
        query=query,
        original_answer=original_answer,
        similarity_scores=similarity_scores,
        chunks=original_chunks,
    )
    
    # Step 2: Apply healing strategies
    improved_chunks = original_chunks.copy()
    healing_notes = [diagnosis["explanation"]]
    
    # Strategy A: Expand query and re-retrieve
    if "expand_query" in diagnosis["strategies"] or "semantic_expansion" in diagnosis["strategies"]:
        logger.info("🔄 Applying strategy: Query Expansion")
        expanded_queries = expand_query(query)
        
        all_chunks = list(original_chunks)  # Start with original chunks
        seen_ids = {c["id"] for c in original_chunks}
        
        for alt_query in expanded_queries[1:]:  # Skip the original (already retrieved)
            alt_embedding = embed_text(alt_query)
            alt_chunks = similarity_search(
                alt_embedding,
                top_k=TOP_K_RESULTS + 2,
                threshold=max(0.2, SIMILARITY_THRESHOLD - 0.1),  # Lower threshold
            )
            
            # Add unique new chunks
            for chunk in alt_chunks:
                if chunk["id"] not in seen_ids:
                    all_chunks.append(chunk)
                    seen_ids.add(chunk["id"])
        
        # Sort by similarity and take the best
        all_chunks.sort(key=lambda x: x.get("similarity", 0), reverse=True)
        improved_chunks = all_chunks[:TOP_K_RESULTS + 3]
        healing_notes.append(f"Expanded query into {len(expanded_queries)} variants, retrieved {len(improved_chunks)} unique chunks")
    
    # Strategy B: Lower threshold to get more chunks
    if "expand_retrieval" in diagnosis["strategies"] or "lower_threshold" in diagnosis["strategies"]:
        logger.info("📥 Applying strategy: Lowered similarity threshold")
        query_embedding = embed_text(query)
        more_chunks = similarity_search(
            query_embedding,
            top_k=TOP_K_RESULTS * 2,
            threshold=0.15,  # Much lower threshold
        )
        
        seen_ids = {c["id"] for c in improved_chunks}
        for chunk in more_chunks:
            if chunk["id"] not in seen_ids:
                improved_chunks.append(chunk)
                seen_ids.add(chunk["id"])
        
        healing_notes.append(f"Retrieved {len(improved_chunks)} chunks with lower threshold")
    
    # Step 3: Build improved context and generate better answer
    improved_context = build_context_string(improved_chunks, max_context_length=4000)
    
    # Step 4: Use enhanced prompt for generation
    if "force_detail" in diagnosis["strategies"]:
        enhanced_query = (
            f"{query}\n\n"
            "Please provide a DETAILED, COMPREHENSIVE answer including:\n"
            "- Specific requirements or steps\n"
            "- Exact timelines or numbers if available\n"
            "- Relevant CFR section numbers\n"
            "- Practical guidance for a regulatory professional"
        )
    else:
        enhanced_query = query
    
    improved_answer, model_used, response_time = generate_answer(enhanced_query, improved_context)
    
    # Step 5: Save the improvement to the database
    improvement_reason = " | ".join(healing_notes)
    save_improved_answer(
        query_id=query_id,
        improved_answer=improved_answer,
        original_answer=original_answer,
        improvement_reason=improvement_reason,
    )
    
    logger.info(f"✅ Self-healing complete. Diagnosis: {diagnosis['issues']} | Used {len(improved_chunks)} chunks")
    
    return {
        "success":            True,
        "improved_answer":    improved_answer,
        "original_answer":    original_answer,
        "improvement_reason": improvement_reason,
        "diagnosis":          diagnosis,
        "chunks_used":        len(improved_chunks),
        "model_used":         model_used,
        "citations":          get_source_citations(improved_chunks),
    }


def get_healing_stats() -> Dict:
    """
    Get statistics about the self-healing system's performance.
    Used in the dashboard.
    """
    summary = get_analytics_summary()
    
    total_feedback   = (summary.get("positive_feedback", 0) or 0) + (summary.get("negative_feedback", 0) or 0)
    total_healed     = summary.get("total_healed", 0) or 0
    negative_feedback = summary.get("negative_feedback", 0) or 0
    
    healing_rate = (
        round(100 * total_healed / negative_feedback, 1)
        if negative_feedback > 0 else 0.0
    )
    
    return {
        "total_feedback":     total_feedback,
        "positive_feedback":  summary.get("positive_feedback", 0) or 0,
        "negative_feedback":  negative_feedback,
        "total_healed":       total_healed,
        "healing_rate":       healing_rate,
        "accuracy_score":     summary.get("accuracy_score", 0) or 0,
    }
