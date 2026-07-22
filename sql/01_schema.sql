-- =============================================================================
-- sql/01_schema.sql — Complete Database Schema for FDA RAG System
-- =============================================================================
-- 
-- BEGINNER NOTE:
--   This file creates all the tables we need.
--   Run this ONCE to set up the database.
--   The pgvector extension lets us store and search "embeddings"
--   (embeddings are lists of numbers that represent meaning of text)
--
-- Run with: psql -U postgres -d fda_rag_db -f sql/01_schema.sql
-- =============================================================================


-- ─────────────────────────────────────────────────────────────────────────────
-- STEP 1: Enable the pgvector extension
-- This adds the 'vector' data type to PostgreSQL
-- Without this, we cannot store embeddings!
-- ─────────────────────────────────────────────────────────────────────────────
CREATE EXTENSION IF NOT EXISTS vector;


-- ─────────────────────────────────────────────────────────────────────────────
-- STEP 2: Documents table
-- Stores metadata about each uploaded PDF/document
-- ─────────────────────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS documents (
    id            SERIAL PRIMARY KEY,          -- Auto-incrementing unique ID
    filename      TEXT NOT NULL,               -- Original filename (e.g., "510k_guidance.pdf")
    title         TEXT,                        -- Human-readable title
    category      TEXT DEFAULT 'General Regulatory',  -- FDA category
    file_size_kb  INTEGER,                     -- Size in kilobytes
    page_count    INTEGER,                     -- Number of pages
    chunk_count   INTEGER DEFAULT 0,           -- How many chunks we split it into
    uploaded_at   TIMESTAMP DEFAULT NOW(),     -- When was it uploaded
    is_active     BOOLEAN DEFAULT TRUE         -- Can we soft-delete documents
);

-- Add a comment explaining the table
COMMENT ON TABLE documents IS 'Stores metadata for each uploaded FDA document';


-- ─────────────────────────────────────────────────────────────────────────────
-- STEP 3: Chunks table
-- Each document is split into small pieces ("chunks") for better search.
-- Each chunk gets an "embedding" — a list of 384 numbers representing its meaning.
-- ─────────────────────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS chunks (
    id            SERIAL PRIMARY KEY,
    document_id   INTEGER REFERENCES documents(id) ON DELETE CASCADE,  -- Link to parent doc
    chunk_index   INTEGER NOT NULL,            -- Position of this chunk in the document
    content       TEXT NOT NULL,              -- The actual text content of this chunk
    embedding     vector(384),               -- 384-dimensional embedding (from all-MiniLM-L6-v2)
    token_count   INTEGER,                   -- Approximate word count
    page_number   INTEGER,                   -- Which page this chunk came from
    created_at    TIMESTAMP DEFAULT NOW()
);

COMMENT ON TABLE chunks IS 'Text chunks from documents, each with a vector embedding for semantic search';
COMMENT ON COLUMN chunks.embedding IS '384-dim vector from all-MiniLM-L6-v2 model; used for cosine similarity search';

-- Create an index for fast vector similarity search
-- ivfflat = Inverted File with Flat quantization — best for < 1M vectors
-- lists = 100 means we create 100 "buckets" for approximate nearest neighbor search
CREATE INDEX IF NOT EXISTS chunks_embedding_idx 
    ON chunks USING ivfflat (embedding vector_cosine_ops)
    WITH (lists = 100);


-- ─────────────────────────────────────────────────────────────────────────────
-- STEP 4: Queries table
-- Logs every question the user asks, along with the answer we generated
-- This is essential for analytics and self-healing!
-- ─────────────────────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS queries (
    id                SERIAL PRIMARY KEY,
    query_text        TEXT NOT NULL,          -- The user's question
    query_embedding   vector(384),            -- Embedding of the question
    answer_text       TEXT,                   -- The generated answer
    retrieved_chunks  INTEGER[],              -- Array of chunk IDs we used
    similarity_scores FLOAT[],               -- Similarity score for each chunk
    category          TEXT,                  -- Auto-detected FDA category
    response_time_ms  INTEGER,               -- How long did it take to answer?
    model_used        TEXT DEFAULT 'mock',   -- Which LLM was used
    session_id        TEXT,                  -- Browser session ID
    created_at        TIMESTAMP DEFAULT NOW()
);

COMMENT ON TABLE queries IS 'Log of all user queries and generated answers for analytics and self-healing';


-- ─────────────────────────────────────────────────────────────────────────────
-- STEP 5: Feedback table
-- When users click 👍 or 👎, we store it here.
-- This is the core of the SELF-HEALING mechanism!
-- ─────────────────────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS feedback (
    id              SERIAL PRIMARY KEY,
    query_id        INTEGER REFERENCES queries(id) ON DELETE CASCADE,
    rating          SMALLINT NOT NULL CHECK (rating IN (1, -1)),  -- 1 = thumbs up, -1 = thumbs down
    comment         TEXT,                    -- Optional text feedback
    improved_answer TEXT,                    -- The self-healed improved answer
    was_improved    BOOLEAN DEFAULT FALSE,   -- Did self-healing kick in?
    created_at      TIMESTAMP DEFAULT NOW()
);

COMMENT ON TABLE feedback IS 'User feedback (thumbs up/down) used to trigger self-healing improvements';


-- ─────────────────────────────────────────────────────────────────────────────
-- STEP 6: Self-healing log
-- Tracks which queries were improved and how
-- ─────────────────────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS healing_log (
    id                  SERIAL PRIMARY KEY,
    query_id            INTEGER REFERENCES queries(id),
    original_answer     TEXT,
    improved_answer     TEXT,
    improvement_reason  TEXT,               -- Why did we improve? (e.g., "low similarity, vague answer")
    improvement_score   FLOAT,             -- Estimated quality improvement (0–1)
    healed_at           TIMESTAMP DEFAULT NOW()
);

COMMENT ON TABLE healing_log IS 'Log of self-healing events — tracks when and how answers were improved';


-- ─────────────────────────────────────────────────────────────────────────────
-- STEP 7: Analytics summary view
-- A pre-computed view for fast dashboard loading
-- ─────────────────────────────────────────────────────────────────────────────
CREATE OR REPLACE VIEW analytics_summary AS
SELECT
    -- Total counts
    (SELECT COUNT(*) FROM documents WHERE is_active = TRUE)   AS total_documents,
    (SELECT COUNT(*) FROM chunks)                              AS total_chunks,
    (SELECT COUNT(*) FROM queries)                             AS total_queries,
    
    -- Feedback counts
    (SELECT COUNT(*) FROM feedback WHERE rating = 1)          AS positive_feedback,
    (SELECT COUNT(*) FROM feedback WHERE rating = -1)         AS negative_feedback,
    
    -- Self-healing stats
    (SELECT COUNT(*) FROM healing_log)                        AS total_healed,
    
    -- Calculated accuracy (% positive feedback)
    CASE 
        WHEN (SELECT COUNT(*) FROM feedback) = 0 THEN 0
        ELSE ROUND(
            100.0 * (SELECT COUNT(*) FROM feedback WHERE rating = 1) 
            / (SELECT COUNT(*) FROM feedback), 
            1
        )
    END AS accuracy_score,
    
    NOW() AS calculated_at;

COMMENT ON VIEW analytics_summary IS 'Pre-computed dashboard metrics — refreshed on each query';


-- ─────────────────────────────────────────────────────────────────────────────
-- STEP 8: Useful indexes for performance
-- ─────────────────────────────────────────────────────────────────────────────
CREATE INDEX IF NOT EXISTS queries_created_at_idx ON queries(created_at DESC);
CREATE INDEX IF NOT EXISTS queries_category_idx   ON queries(category);
CREATE INDEX IF NOT EXISTS feedback_query_id_idx  ON feedback(query_id);
CREATE INDEX IF NOT EXISTS feedback_rating_idx    ON feedback(rating);
CREATE INDEX IF NOT EXISTS chunks_document_id_idx ON chunks(document_id);

-- ─────────────────────────────────────────────────────────────────────────────
-- Done! Schema created successfully.
-- ─────────────────────────────────────────────────────────────────────────────
SELECT 'FDA RAG Schema created successfully! ✅' AS status;
