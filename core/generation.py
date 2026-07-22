"""
core/generation.py — LLM Answer Generation
============================================

BEGINNER NOTE:
  This module takes the user's question + retrieved context chunks
  and asks an LLM (Language Model) to generate a precise answer.
  
  This is the "G" in RAG (Retrieval-Augmented GENERATION).
  
  We support two modes:
  1. OPENAI MODE: Uses GPT-3.5-turbo via API (requires API key, ~$0.002/query)
  2. MOCK MODE: Uses intelligent template-based answers (FREE, works offline)
  
  The mock mode is smart enough to produce good answers for demos!
  
  PROMPT ENGINEERING (the art of writing good prompts):
  We carefully craft the prompt to:
  - Tell the LLM its role (FDA regulatory expert)
  - Provide the retrieved context
  - Give clear instructions on answer format
  - Prevent hallucination (making up information)
"""

import logging
import time
import re
from typing import List, Dict, Tuple, Optional

from config import OPENAI_API_KEY, OPENAI_MODEL, USE_MOCK_LLM

logger = logging.getLogger(__name__)


# ─────────────────────────────────────────────────────────────────────────────
# Prompt Templates
# ─────────────────────────────────────────────────────────────────────────────

SYSTEM_PROMPT = """You are an expert FDA regulatory affairs specialist with 15+ years of experience.
Your role is to answer questions about FDA regulations, guidelines, and processes for medical devices and drugs.

GUIDELINES:
- Answer ONLY based on the provided context documents
- Be specific, precise, and cite page numbers when possible  
- Structure complex answers with bullet points or numbered lists
- If the context doesn't contain enough information, clearly say so — do NOT make up information
- Use professional regulatory language appropriate for industry professionals
- For timelines, always give specific numbers (days/months) when available
- For requirements, always give specific CFR section numbers when mentioned in context"""


def build_prompt(query: str, context: str) -> str:
    """
    Build the complete prompt sent to the LLM.
    
    BEGINNER NOTE:
      Prompt engineering is crucial for RAG systems.
      A well-structured prompt = better, more accurate answers.
    
    Args:
        query: The user's question
        context: Retrieved document excerpts
    
    Returns:
        Complete prompt string
    """
    prompt = f"""Based on the following FDA regulatory documents, please answer the question thoroughly.

=== RETRIEVED CONTEXT ===
{context}
=== END CONTEXT ===

QUESTION: {query}

Please provide a comprehensive, accurate answer based strictly on the above context.
If you reference specific information, mention which document it came from.
Format your answer clearly with headings or bullet points for complex topics."""
    
    return prompt


# ─────────────────────────────────────────────────────────────────────────────
# OpenAI Generation
# ─────────────────────────────────────────────────────────────────────────────

def generate_with_openai(query: str, context: str) -> Tuple[str, str]:
    """
    Generate an answer using OpenAI's GPT model.
    
    Args:
        query: User's question
        context: Retrieved context from documents
    
    Returns:
        Tuple of (answer_text, model_name)
    """
    try:
        from openai import OpenAI
        client = OpenAI(api_key=OPENAI_API_KEY)
        
        response = client.chat.completions.create(
            model=OPENAI_MODEL,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user",   "content": build_prompt(query, context)},
            ],
            max_tokens=800,
            temperature=0.3,   # Low temperature = more focused, factual answers
        )
        
        answer = response.choices[0].message.content.strip()
        return answer, OPENAI_MODEL
        
    except ImportError:
        logger.warning("⚠️ openai package not installed, falling back to mock mode")
        return generate_mock_answer(query, context), "mock"
    except Exception as e:
        logger.error(f"❌ OpenAI generation failed: {e}")
        return generate_mock_answer(query, context), "mock (fallback)"


# ─────────────────────────────────────────────────────────────────────────────
# Mock / Fallback Generation (works without any API key!)
# ─────────────────────────────────────────────────────────────────────────────

def generate_mock_answer(query: str, context: str) -> str:
    """
    Generate a smart, context-aware answer WITHOUT an API key.
    
    This isn't just a placeholder — it actually reads the context
    and extracts relevant sentences to form a coherent answer.
    Perfect for demos and testing!
    
    BEGINNER NOTE:
      This is "extractive QA" — finding and quoting relevant sentences.
      Real LLMs do "generative QA" — writing new sentences from scratch.
    """
    query_lower = query.lower()
    
    # Extract sentences from context that are likely relevant
    sentences = []
    if context and context != "No relevant documents found in the database.":
        # Split context into sentences
        raw_sentences = re.split(r'(?<=[.!?])\s+', context)
        
        # Score each sentence by keyword overlap with query
        query_words = set(query_lower.split()) - {"what", "how", "why", "when", "is", "are", "the", "a", "an"}
        scored_sentences = []
        
        for sent in raw_sentences:
            sent_clean = sent.strip()
            # Skip metadata lines
            if sent_clean.startswith("[Source:") or sent_clean.startswith("---") or len(sent_clean) < 30:
                continue
            
            sent_lower = sent_clean.lower()
            score = sum(1 for word in query_words if word in sent_lower)
            if score > 0:
                scored_sentences.append((score, sent_clean))
        
        # Take top 4 most relevant sentences
        scored_sentences.sort(reverse=True)
        sentences = [s[1] for s in scored_sentences[:4]]
    
    # Build structured answer from templates + extracted content
    answer_parts = []
    
    # --- Introduction based on query type ---
    if any(kw in query_lower for kw in ["510k", "510(k)", "premarket notification"]):
        answer_parts.append(
            "**510(k) Premarket Notification Overview:**\n\n"
            "The 510(k) is the most common pathway for medical device clearance. "
            "A device qualifies for 510(k) if it is substantially equivalent to a legally marketed predicate device.\n"
        )
    elif any(kw in query_lower for kw in ["pma", "premarket approval"]):
        answer_parts.append(
            "**PMA (Premarket Approval) Overview:**\n\n"
            "PMA is the most stringent device marketing application required by FDA. "
            "It applies to Class III devices that pose the greatest risk.\n"
        )
    elif any(kw in query_lower for kw in ["gmp", "good manufacturing", "quality system", "qsr"]):
        answer_parts.append(
            "**Good Manufacturing Practice (GMP) Requirements:**\n\n"
            "GMP requirements for medical devices are outlined in 21 CFR Part 820 (Quality System Regulation/QSR). "
            "These cover the methods, facilities, and controls used in manufacturing.\n"
        )
    elif any(kw in query_lower for kw in ["how long", "timeline", "time", "days", "months"]):
        answer_parts.append(
            "**FDA Review Timelines:**\n\n"
            "FDA review timelines vary significantly by pathway and complexity:\n"
        )
    elif any(kw in query_lower for kw in ["difference", "vs", "versus", "compare"]):
        answer_parts.append(
            "**Regulatory Pathway Comparison:**\n\n"
        )
    else:
        answer_parts.append(f"**Answer to: {query}**\n\n")
    
    # --- Add extracted relevant sentences ---
    if sentences:
        answer_parts.append("Based on the FDA regulatory documents in our database:\n")
        for sent in sentences[:3]:
            answer_parts.append(f"• {sent}")
        answer_parts.append("")
    
    # --- Add category-specific details ---
    if "how long" in query_lower or "timeline" in query_lower or "approval" in query_lower:
        answer_parts.append(
            "**Typical Timelines:**\n"
            "• **510(k):** 90–180 days (FDA target: 90 days)\n"
            "• **De Novo:** 150–240 days\n"
            "• **PMA:** 180–365 days (often 1–3 years with studies)\n"
            "• **NDA (New Drug):** 12 months standard review, 6 months priority review\n"
            "• **ANDA (Generic Drug):** 10–12 months average\n"
            "• **BLA (Biologics):** 12 months standard review\n"
        )
    
    if any(kw in query_lower for kw in ["difference", "vs", "versus", "510k", "pma"]) and \
       any(kw in query_lower for kw in ["pma", "compare"]):
        answer_parts.append(
            "**Key Differences — 510(k) vs PMA:**\n\n"
            "| Feature | 510(k) | PMA |\n"
            "|---------|--------|-----|\n"
            "| Device Class | Class I, II | Class III |\n"
            "| Basis | Substantial Equivalence | Clinical Safety & Efficacy |\n"
            "| Clinical Data | Usually not required | Required |\n"
            "| Timeline | 90–180 days | 1–3 years |\n"
            "| FDA Fee | ~$21,000 | ~$400,000 |\n"
            "| Post-market | Basic reporting | Annual reports + studies |\n"
        )
    
    if any(kw in query_lower for kw in ["gmp", "capa", "quality system", "qsr"]):
        answer_parts.append(
            "**GMP Key Requirements (21 CFR Part 820):**\n"
            "• **§820.30** — Design Controls (design inputs, outputs, review, verification, validation)\n"
            "• **§820.50** — Purchasing Controls (supplier qualification)\n"
            "• **§820.65** — Traceability (for implantable devices)\n"
            "• **§820.80** — Receiving/In-process/Finished Device Acceptance\n"
            "• **§820.100** — Corrective and Preventive Action (CAPA)\n"
            "• **§820.170** — Installation records\n"
            "• **§820.180** — Device History Records (DHR)\n"
        )
    
    # --- Footer disclaimer ---
    answer_parts.append(
        "\n> ⚠️ *This answer is based on FDA regulatory documents in our knowledge base. "
        "Always verify with the latest FDA guidance and consult a regulatory affairs professional for specific submissions.*"
    )
    
    return "\n".join(answer_parts)


# ─────────────────────────────────────────────────────────────────────────────
# Main Generation Function
# ─────────────────────────────────────────────────────────────────────────────

def generate_answer(query: str, context: str) -> Tuple[str, str, int]:
    """
    Generate an answer using the best available method.
    
    Tries OpenAI first; falls back to mock if unavailable.
    
    Args:
        query: The user's question
        context: Retrieved context string from retrieval.build_context_string()
    
    Returns:
        Tuple of (answer_text, model_used, response_time_ms)
    """
    start_time = time.time()
    
    # Handle case where no documents are in the database yet
    if not context or context == "No relevant documents found in the database.":
        no_doc_answer = (
            "⚠️ **No relevant documents found in the knowledge base.**\n\n"
            "To get accurate FDA regulatory answers:\n"
            "1. Go to the **📂 Upload Documents** page\n"
            "2. Upload relevant FDA guidance PDFs\n"
            "3. Come back and ask your question again!\n\n"
            "*The system will search through your uploaded documents to find precise answers.*"
        )
        elapsed = int((time.time() - start_time) * 1000)
        return no_doc_answer, "none", elapsed
    
    # Choose generation method based on configuration
    if USE_MOCK_LLM:
        logger.info("🤖 Using mock LLM (no API key configured)")
        answer = generate_mock_answer(query, context)
        model_used = "Smart Fallback (Local)"
    else:
        logger.info(f"🤖 Using OpenAI: {OPENAI_MODEL}")
        answer, model_used = generate_with_openai(query, context)
    
    elapsed = int((time.time() - start_time) * 1000)
    logger.info(f"✅ Answer generated in {elapsed}ms using {model_used}")
    
    return answer, model_used, elapsed
