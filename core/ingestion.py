"""
core/ingestion.py — PDF Parsing, Chunking, and Storing
=======================================================

BEGINNER NOTE:
  "Ingestion" is the process of taking raw documents (PDFs) and preparing
  them for our RAG system. It has 3 main steps:
  
  1. PARSE: Extract text from PDF pages
  2. CHUNK: Split the text into smaller overlapping pieces
  3. EMBED & STORE: Convert each chunk to a vector and save to database
  
  Why do we split into chunks?
  - LLMs have a "context window" limit (can't read 100-page PDFs at once)
  - Smaller, focused chunks → better, more precise answers
  - Overlapping chunks ensure we don't lose meaning at boundaries
  
  WHY OVERLAP?
  Imagine this sentence cut at a chunk boundary:
    Chunk 1: "...The FDA requires a 510k when..."
    Chunk 2: "...the device is substantially equivalent..."
  With overlap, both chunks would contain the full sentence!
"""

import os
import logging
from typing import List, Dict, Tuple, Optional
import re

from config import CHUNK_SIZE, CHUNK_OVERLAP
from core.embeddings import embed_texts_batch
from core.database import insert_document, insert_chunks_batch, update_document_chunk_count

logger = logging.getLogger(__name__)


# ─────────────────────────────────────────────────────────────────────────────
# PDF Text Extraction
# ─────────────────────────────────────────────────────────────────────────────

def extract_text_from_pdf(file_path: str) -> Tuple[str, int]:
    """
    Extract all text from a PDF file using PyMuPDF (fitz).
    
    Args:
        file_path: Path to the PDF file
    
    Returns:
        Tuple of (full_text, page_count)
    """
    try:
        import fitz  # PyMuPDF — best PDF library for Python
        
        doc = fitz.open(file_path)
        page_count = len(doc)
        full_text = ""
        
        for page_num, page in enumerate(doc):
            # Extract text from this page
            page_text = page.get_text("text")  # "text" mode = plain text
            
            # Add a page marker so we can track which page chunks came from
            full_text += f"\n--- PAGE {page_num + 1} ---\n"
            full_text += page_text
        
        doc.close()
        
        # Clean up the text
        full_text = _clean_text(full_text)
        
        logger.info(f"✅ Extracted text from {page_count} pages ({len(full_text)} characters)")
        return full_text, page_count
        
    except ImportError:
        logger.error("❌ PyMuPDF not installed! Run: pip install PyMuPDF")
        raise
    except Exception as e:
        logger.error(f"❌ Failed to extract PDF text: {e}")
        raise


def extract_text_from_uploaded_file(uploaded_file) -> Tuple[str, int]:
    """
    Extract text from a Streamlit UploadedFile object.
    (Streamlit gives us a file-like object, not a path)
    """
    import fitz
    import tempfile
    
    # Save the uploaded file to a temp file, then open with fitz
    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp_file:
        tmp_file.write(uploaded_file.read())
        tmp_path = tmp_file.name
    
    try:
        text, page_count = extract_text_from_pdf(tmp_path)
        return text, page_count
    finally:
        os.unlink(tmp_path)  # Clean up temp file


def _clean_text(text: str) -> str:
    """
    Clean extracted PDF text:
    - Remove excessive whitespace
    - Fix encoding artifacts
    - Normalize line breaks
    """
    # Remove multiple consecutive newlines (keep max 2)
    text = re.sub(r'\n{3,}', '\n\n', text)
    
    # Remove multiple consecutive spaces
    text = re.sub(r' {3,}', ' ', text)
    
    # Remove common PDF artifacts (form feed characters, etc.)
    text = text.replace('\x0c', '\n')
    
    # Strip leading/trailing whitespace
    text = text.strip()
    
    return text


# ─────────────────────────────────────────────────────────────────────────────
# Text Chunking
# ─────────────────────────────────────────────────────────────────────────────

def split_into_chunks(text: str, chunk_size: int = CHUNK_SIZE,
                      overlap: int = CHUNK_OVERLAP) -> List[Dict]:
    """
    Split text into overlapping chunks of roughly chunk_size words.
    
    BEGINNER ANALOGY:
      Imagine you have a very long book (text).
      You cut it into pages (chunks) of 500 words each.
      But you also copy the last 50 words from the previous page
      onto the start of the next page (overlap).
      This way, ideas that span page boundaries aren't lost.
    
    Args:
        text: Full document text
        chunk_size: Target number of words per chunk
        overlap: Number of words to repeat between adjacent chunks
    
    Returns:
        List of dicts: {chunk_index, content, token_count, page_number}
    """
    # Split into individual words
    words = text.split()
    
    if not words:
        return []
    
    chunks = []
    start = 0
    chunk_index = 0
    
    while start < len(words):
        # End position for this chunk
        end = min(start + chunk_size, len(words))
        
        # Extract the words for this chunk
        chunk_words = words[start:end]
        chunk_text = " ".join(chunk_words)
        
        # Try to detect which page this chunk is from
        page_number = _extract_page_number(chunk_text, chunk_index)
        
        # Clean page markers from the chunk text (they're not useful for search)
        clean_chunk = re.sub(r'--- PAGE \d+ ---', '', chunk_text).strip()
        
        # Only add non-empty chunks with minimum content
        if len(clean_chunk) > 50:  # Skip very short fragments
            chunks.append({
                "chunk_index":  chunk_index,
                "content":      clean_chunk,
                "token_count":  len(chunk_words),
                "page_number":  page_number,
            })
            chunk_index += 1
        
        # Move start forward by (chunk_size - overlap)
        # This creates the overlapping effect
        if end == len(words):
            break  # We've processed all text
        start = end - overlap
    
    logger.info(f"✅ Split text into {len(chunks)} chunks "
                f"(avg {sum(c['token_count'] for c in chunks) // max(len(chunks),1)} words/chunk)")
    return chunks


def _extract_page_number(text: str, chunk_index: int) -> int:
    """Extract page number from the page marker we inserted during parsing."""
    match = re.search(r'--- PAGE (\d+) ---', text)
    if match:
        return int(match.group(1))
    return chunk_index  # Fall back to chunk index as approximate page


# ─────────────────────────────────────────────────────────────────────────────
# Main Ingestion Pipeline
# ─────────────────────────────────────────────────────────────────────────────

def ingest_document(
    uploaded_file,
    title: str,
    category: str,
    progress_callback=None
) -> Dict:
    """
    MAIN FUNCTION: Complete ingestion pipeline for one document.
    
    Steps:
      1. Extract text from PDF
      2. Split into chunks
      3. Generate embeddings for all chunks (batch)
      4. Store document metadata in DB
      5. Store all chunks + embeddings in DB
    
    Args:
        uploaded_file: Streamlit UploadedFile object
        title: Human-readable document title
        category: FDA category string
        progress_callback: Optional function(step, total, message) for progress bars
    
    Returns:
        Dict with ingestion results: {doc_id, chunk_count, success, message}
    """
    filename = uploaded_file.name
    file_size_kb = len(uploaded_file.getvalue()) // 1024
    
    def update_progress(step, total, message):
        if progress_callback:
            progress_callback(step, total, message)
        logger.info(f"[{step}/{total}] {message}")
    
    try:
        # ── STEP 1: Extract text from PDF ──────────────────────────────────
        update_progress(1, 5, f"📄 Extracting text from {filename}...")
        uploaded_file.seek(0)  # Reset file pointer to start
        text, page_count = extract_text_from_uploaded_file(uploaded_file)
        
        if not text:
            return {"success": False, "message": "Could not extract text from PDF. Is it a scanned image PDF?"}
        
        # ── STEP 2: Split into chunks ───────────────────────────────────────
        update_progress(2, 5, f"✂️ Splitting into chunks...")
        chunks = split_into_chunks(text)
        
        if not chunks:
            return {"success": False, "message": "No text chunks could be created from this document."}
        
        # ── STEP 3: Generate embeddings ─────────────────────────────────────
        update_progress(3, 5, f"🧠 Generating embeddings for {len(chunks)} chunks...")
        chunk_texts = [c["content"] for c in chunks]
        embeddings = embed_texts_batch(chunk_texts)
        
        # ── STEP 4: Store document in database ──────────────────────────────
        update_progress(4, 5, f"💾 Saving to database...")
        doc_id = insert_document(
            filename=filename,
            title=title,
            category=category,
            file_size_kb=file_size_kb,
            page_count=page_count,
        )
        
        # ── STEP 5: Store chunks with embeddings ────────────────────────────
        # Combine chunk metadata with their embeddings
        chunks_with_embeddings = []
        for chunk, embedding in zip(chunks, embeddings):
            chunks_with_embeddings.append({
                "document_id": doc_id,
                "chunk_index": chunk["chunk_index"],
                "content":     chunk["content"],
                "embedding":   embedding,
                "token_count": chunk["token_count"],
                "page_number": chunk["page_number"],
            })
        
        inserted_count = insert_chunks_batch(chunks_with_embeddings)
        update_document_chunk_count(doc_id, inserted_count)
        
        update_progress(5, 5, f"✅ Done! Ingested {inserted_count} chunks from {page_count} pages")
        
        return {
            "success":     True,
            "doc_id":      doc_id,
            "chunk_count": inserted_count,
            "page_count":  page_count,
            "message":     f"Successfully ingested '{filename}' — {inserted_count} chunks from {page_count} pages",
        }
    
    except Exception as e:
        logger.error(f"❌ Ingestion failed for {filename}: {e}", exc_info=True)
        return {
            "success": False,
            "message": f"Ingestion failed: {str(e)}",
        }


def ingest_text_document(content: str, filename: str, title: str, category: str) -> Dict:
    """
    Ingest a plain text document (not a PDF).
    Useful for adding text-based FDA guidance directly.
    """
    try:
        chunks = split_into_chunks(content)
        chunk_texts = [c["content"] for c in chunks]
        embeddings = embed_texts_batch(chunk_texts)
        
        doc_id = insert_document(
            filename=filename,
            title=title,
            category=category,
            file_size_kb=len(content.encode()) // 1024,
            page_count=1,
        )
        
        chunks_with_embeddings = [
            {
                "document_id": doc_id,
                "chunk_index": c["chunk_index"],
                "content":     c["content"],
                "embedding":   e,
                "token_count": c["token_count"],
                "page_number": c["page_number"],
            }
            for c, e in zip(chunks, embeddings)
        ]
        
        inserted_count = insert_chunks_batch(chunks_with_embeddings)
        update_document_chunk_count(doc_id, inserted_count)
        
        return {"success": True, "doc_id": doc_id, "chunk_count": inserted_count}
    
    except Exception as e:
        return {"success": False, "message": str(e)}
