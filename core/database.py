"""
core/database.py — PostgreSQL + pgvector Connection & Operations
=================================================================

BEGINNER NOTE:
  This module handles ALL database operations.
  Think of it as the "bridge" between our Python code and PostgreSQL.
  
  Key concepts:
  - Connection: A "line" between Python and the database
  - Cursor: Like a pen that executes SQL statements
  - Context Manager (with statement): Automatically closes connections
  
  We use psycopg2 — the most popular PostgreSQL driver for Python.
"""

import psycopg2
import psycopg2.extras
from psycopg2.pool import SimpleConnectionPool
import logging
import json
from typing import Optional, List, Dict, Any, Tuple
from datetime import datetime

# Import our settings
from config import DB_CONFIG, EMBEDDING_DIM

# Set up logging — this prints helpful messages to the console
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s — %(message)s"
)
logger = logging.getLogger(__name__)


# ─────────────────────────────────────────────────────────────────────────────
# Connection Pool
# A "pool" keeps several connections ready so we don't create/destroy them
# for every single database operation (that would be slow!)
# ─────────────────────────────────────────────────────────────────────────────
_pool: Optional[SimpleConnectionPool] = None


def get_pool() -> SimpleConnectionPool:
    """Get or create the connection pool."""
    global _pool
    if _pool is None:
        try:
            _pool = SimpleConnectionPool(
                minconn=1,   # Always keep at least 1 connection ready
                maxconn=10,  # Maximum 10 simultaneous connections
                **DB_CONFIG
            )
            logger.info("✅ Database connection pool created successfully")
        except Exception as e:
            logger.error(f"❌ Failed to create connection pool: {e}")
            raise
    return _pool


def get_connection():
    """Get a connection from the pool."""
    pool = get_pool()
    return pool.getconn()


def release_connection(conn):
    """Return a connection to the pool when done."""
    pool = get_pool()
    pool.putconn(conn)


def test_connection() -> bool:
    """
    Test if we can connect to the database.
    Returns True if successful, False otherwise.
    Called by setup.py to verify everything is working.
    """
    try:
        conn = get_connection()
        with conn.cursor() as cur:
            cur.execute("SELECT version();")
            version = cur.fetchone()[0]
            logger.info(f"✅ PostgreSQL connected: {version[:50]}...")
        release_connection(conn)
        return True
    except Exception as e:
        logger.error(f"❌ Connection test failed: {e}")
        return False


def initialize_schema():
    """
    Create all database tables if they don't exist yet.
    Reads and executes sql/01_schema.sql
    Safe to run multiple times — uses IF NOT EXISTS.
    """
    import os
    schema_file = os.path.join(os.path.dirname(os.path.dirname(__file__)), "sql", "01_schema.sql")
    
    try:
        with open(schema_file, "r") as f:
            schema_sql = f.read()
        
        conn = get_connection()
        try:
            with conn.cursor() as cur:
                cur.execute(schema_sql)
            conn.commit()
            logger.info("✅ Database schema initialized successfully")
        finally:
            release_connection(conn)
        return True
    except FileNotFoundError:
        logger.error(f"❌ Schema file not found: {schema_file}")
        return False
    except Exception as e:
        logger.error(f"❌ Schema initialization failed: {e}")
        return False


# ─────────────────────────────────────────────────────────────────────────────
# Document Operations
# ─────────────────────────────────────────────────────────────────────────────

def insert_document(filename: str, title: str, category: str, 
                    file_size_kb: int, page_count: int) -> int:
    """
    Insert a new document record and return its ID.
    
    Args:
        filename: Original filename of the uploaded PDF
        title: Human-readable title
        category: FDA category (e.g., "510(k) Clearance")
        file_size_kb: File size in kilobytes
        page_count: Number of pages in the document
    
    Returns:
        The new document's database ID (integer)
    """
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                INSERT INTO documents (filename, title, category, file_size_kb, page_count)
                VALUES (%s, %s, %s, %s, %s)
                RETURNING id;
            """, (filename, title, category, file_size_kb, page_count))
            doc_id = cur.fetchone()[0]
        conn.commit()
        logger.info(f"✅ Inserted document: {filename} (ID={doc_id})")
        return doc_id
    except Exception as e:
        conn.rollback()
        logger.error(f"❌ Failed to insert document {filename}: {e}")
        raise
    finally:
        release_connection(conn)


def update_document_chunk_count(doc_id: int, chunk_count: int):
    """Update the chunk count for a document after ingestion."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "UPDATE documents SET chunk_count = %s WHERE id = %s;",
                (chunk_count, doc_id)
            )
        conn.commit()
    finally:
        release_connection(conn)


def get_all_documents() -> List[Dict]:
    """Fetch all active documents for the upload page list."""
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute("""
                SELECT id, filename, title, category, file_size_kb, 
                       page_count, chunk_count, uploaded_at
                FROM documents
                WHERE is_active = TRUE
                ORDER BY uploaded_at DESC;
            """)
            return [dict(row) for row in cur.fetchall()]
    finally:
        release_connection(conn)


# ─────────────────────────────────────────────────────────────────────────────
# Chunk Operations
# ─────────────────────────────────────────────────────────────────────────────

def insert_chunks_batch(chunks: List[Dict]) -> int:
    """
    Insert multiple chunks at once (batch insert is MUCH faster than one-by-one).
    
    Args:
        chunks: List of dicts with keys:
                document_id, chunk_index, content, embedding, token_count, page_number
    
    Returns:
        Number of chunks inserted
    """
    if not chunks:
        return 0
    
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            # Use execute_values for efficient batch insert
            psycopg2.extras.execute_values(
                cur,
                """
                INSERT INTO chunks (document_id, chunk_index, content, embedding, token_count, page_number)
                VALUES %s;
                """,
                [
                    (
                        c["document_id"],
                        c["chunk_index"],
                        c["content"],
                        c["embedding"],   # This is a list of floats — psycopg2 handles the conversion
                        c["token_count"],
                        c.get("page_number", 0),
                    )
                    for c in chunks
                ],
                template="(%s, %s, %s, %s::vector, %s, %s)"  # ::vector casts to pgvector type
            )
        conn.commit()
        logger.info(f"✅ Batch inserted {len(chunks)} chunks")
        return len(chunks)
    except Exception as e:
        conn.rollback()
        logger.error(f"❌ Batch chunk insert failed: {e}")
        raise
    finally:
        release_connection(conn)


def similarity_search(query_embedding: List[float], top_k: int = 5, 
                      threshold: float = 0.3) -> List[Dict]:
    """
    Find the most semantically similar chunks to a query.
    
    This is the HEART of the RAG system!
    We convert the query to an embedding, then find chunks with
    similar embeddings using cosine similarity.
    
    Args:
        query_embedding: The embedding vector for the user's question
        top_k: How many results to return
        threshold: Minimum similarity score (0=no filter, 1=exact match)
    
    Returns:
        List of chunks ordered by similarity (most similar first)
    """
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute("""
                SELECT 
                    c.id,
                    c.content,
                    c.chunk_index,
                    c.page_number,
                    c.token_count,
                    d.filename,
                    d.title AS doc_title,
                    d.category,
                    -- cosine similarity: 1 - cosine_distance
                    -- <=> is the pgvector cosine distance operator
                    1 - (c.embedding <=> %s::vector) AS similarity
                FROM chunks c
                JOIN documents d ON d.id = c.document_id
                WHERE d.is_active = TRUE
                  AND 1 - (c.embedding <=> %s::vector) >= %s
                ORDER BY c.embedding <=> %s::vector  -- ascending distance = descending similarity
                LIMIT %s;
            """, (query_embedding, query_embedding, threshold, query_embedding, top_k))
            
            results = [dict(row) for row in cur.fetchall()]
            logger.info(f"🔍 Retrieved {len(results)} chunks (top similarity: {results[0]['similarity']:.3f if results else 0:.3f})")
            return results
    except Exception as e:
        logger.error(f"❌ Similarity search failed: {e}")
        return []
    finally:
        release_connection(conn)


# ─────────────────────────────────────────────────────────────────────────────
# Query Logging Operations
# ─────────────────────────────────────────────────────────────────────────────

def log_query(query_text: str, query_embedding: List[float], answer_text: str,
              retrieved_chunk_ids: List[int], similarity_scores: List[float],
              category: str, response_time_ms: int, model_used: str,
              session_id: str = "default") -> int:
    """
    Log a complete query-answer pair to the database.
    This data feeds the analytics dashboard and self-healing system.
    
    Returns:
        The new query's database ID
    """
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                INSERT INTO queries 
                    (query_text, query_embedding, answer_text, retrieved_chunks, 
                     similarity_scores, category, response_time_ms, model_used, session_id)
                VALUES (%s, %s::vector, %s, %s, %s, %s, %s, %s, %s)
                RETURNING id;
            """, (
                query_text,
                query_embedding,
                answer_text,
                retrieved_chunk_ids,      # PostgreSQL INTEGER[]
                similarity_scores,         # PostgreSQL FLOAT[]
                category,
                response_time_ms,
                model_used,
                session_id,
            ))
            query_id = cur.fetchone()[0]
        conn.commit()
        return query_id
    except Exception as e:
        conn.rollback()
        logger.error(f"❌ Failed to log query: {e}")
        raise
    finally:
        release_connection(conn)


# ─────────────────────────────────────────────────────────────────────────────
# Feedback Operations
# ─────────────────────────────────────────────────────────────────────────────

def save_feedback(query_id: int, rating: int, comment: str = "") -> int:
    """
    Save user feedback (thumbs up/down) for a query.
    
    Args:
        query_id: ID of the query being rated
        rating: 1 for thumbs up, -1 for thumbs down
        comment: Optional text comment
    
    Returns:
        The feedback record ID
    """
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                INSERT INTO feedback (query_id, rating, comment)
                VALUES (%s, %s, %s)
                RETURNING id;
            """, (query_id, rating, comment))
            feedback_id = cur.fetchone()[0]
        conn.commit()
        logger.info(f"✅ Saved feedback (rating={rating}) for query_id={query_id}")
        return feedback_id
    except Exception as e:
        conn.rollback()
        logger.error(f"❌ Failed to save feedback: {e}")
        raise
    finally:
        release_connection(conn)


def save_improved_answer(query_id: int, improved_answer: str, original_answer: str,
                          improvement_reason: str = ""):
    """Save the self-healed improved answer back to the database."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            # Update feedback record
            cur.execute("""
                UPDATE feedback 
                SET improved_answer = %s, was_improved = TRUE
                WHERE query_id = %s;
            """, (improved_answer, query_id))
            
            # Log the healing event
            cur.execute("""
                INSERT INTO healing_log 
                    (query_id, original_answer, improved_answer, improvement_reason, improvement_score)
                VALUES (%s, %s, %s, %s, %s);
            """, (query_id, original_answer, improved_answer, improvement_reason, 0.85))
        
        conn.commit()
        logger.info(f"🔧 Saved improved answer for query_id={query_id}")
    except Exception as e:
        conn.rollback()
        logger.error(f"❌ Failed to save improved answer: {e}")
        raise
    finally:
        release_connection(conn)


# ─────────────────────────────────────────────────────────────────────────────
# Analytics Operations (for Dashboard)
# ─────────────────────────────────────────────────────────────────────────────

def get_analytics_summary() -> Dict:
    """
    Fetch all metrics for the dashboard in a single query.
    Returns a dict with all the numbers we need to display.
    """
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute("SELECT * FROM analytics_summary;")
            row = cur.fetchone()
            return dict(row) if row else {}
    except Exception as e:
        logger.error(f"❌ Failed to fetch analytics summary: {e}")
        return {}
    finally:
        release_connection(conn)


def get_queries_over_time(days: int = 14) -> List[Dict]:
    """Get query counts grouped by day for the time-series chart."""
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute("""
                SELECT 
                    DATE(created_at) AS date,
                    COUNT(*) AS query_count,
                    AVG(response_time_ms) AS avg_response_ms
                FROM queries
                WHERE created_at >= NOW() - INTERVAL '%s days'
                GROUP BY DATE(created_at)
                ORDER BY date ASC;
            """, (days,))
            return [dict(row) for row in cur.fetchall()]
    finally:
        release_connection(conn)


def get_category_distribution() -> List[Dict]:
    """Get query counts per FDA category for the donut chart."""
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute("""
                SELECT 
                    category,
                    COUNT(*) AS query_count,
                    SUM(CASE WHEN f.rating = 1 THEN 1 ELSE 0 END) AS positive,
                    SUM(CASE WHEN f.rating = -1 THEN 1 ELSE 0 END) AS negative
                FROM queries q
                LEFT JOIN feedback f ON f.query_id = q.id
                WHERE category IS NOT NULL
                GROUP BY category
                ORDER BY query_count DESC;
            """)
            return [dict(row) for row in cur.fetchall()]
    finally:
        release_connection(conn)


def get_recent_queries(limit: int = 10) -> List[Dict]:
    """Get the most recent queries for the dashboard table."""
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute("""
                SELECT 
                    q.id,
                    q.query_text,
                    q.category,
                    q.response_time_ms,
                    q.created_at,
                    f.rating,
                    f.was_improved
                FROM queries q
                LEFT JOIN feedback f ON f.query_id = q.id
                ORDER BY q.created_at DESC
                LIMIT %s;
            """, (limit,))
            return [dict(row) for row in cur.fetchall()]
    finally:
        release_connection(conn)


def get_healing_effectiveness() -> List[Dict]:
    """Get self-healing stats over time for the healing chart."""
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute("""
                SELECT 
                    DATE(healed_at) AS date,
                    COUNT(*) AS healed_count,
                    AVG(improvement_score) AS avg_improvement
                FROM healing_log
                GROUP BY DATE(healed_at)
                ORDER BY date ASC;
            """)
            return [dict(row) for row in cur.fetchall()]
    finally:
        release_connection(conn)


def get_feedback_trend(days: int = 14) -> List[Dict]:
    """Get daily positive/negative feedback counts for trend chart."""
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute("""
                SELECT
                    DATE(f.created_at) AS date,
                    SUM(CASE WHEN f.rating = 1 THEN 1 ELSE 0 END)  AS positive,
                    SUM(CASE WHEN f.rating = -1 THEN 1 ELSE 0 END) AS negative
                FROM feedback f
                WHERE f.created_at >= NOW() - INTERVAL '%s days'
                GROUP BY DATE(f.created_at)
                ORDER BY date ASC;
            """, (days,))
            return [dict(row) for row in cur.fetchall()]
    finally:
        release_connection(conn)
