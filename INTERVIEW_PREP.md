# FDA RAG System — Interview Preparation Guide 🎯

> Complete talking points for presenting your project in a technical interview.
> Memorize the key sentences. Practice the architecture explanation with your hands!

---

## 1. Architecture Overview (2 minutes)

**Opening line:**
> "I built a self-healing RAG system for FDA regulatory intelligence using PostgreSQL with pgvector for vector storage, sentence-transformers for embeddings, and Streamlit for the frontend."

**Core flow to explain:**
1. **Ingestion:** "When a user uploads an FDA PDF, my ingestion pipeline extracts text using PyMuPDF, splits it into 500-word overlapping chunks, generates 384-dimensional embeddings using the all-MiniLM-L6-v2 model, and stores both the text and vectors in PostgreSQL using the pgvector extension."

2. **Retrieval:** "When a user asks a question, I embed their query using the same model, then perform a cosine similarity search against all stored chunk embeddings using pgvector's `<=>` operator. I retrieve the top-K most similar chunks."

3. **Generation:** "The retrieved chunks are assembled into a context string and passed to an LLM with a carefully engineered prompt that instructs it to answer only from the provided context."

4. **Self-healing:** "If a user rates an answer poorly, my self-healing engine diagnoses WHY the answer failed, expands the query using domain-specific synonyms, re-retrieves with a lower similarity threshold, and regenerates a better answer."

---

## 2. Why This Tech Stack?

**PostgreSQL + pgvector:**
> "I chose pgvector over dedicated vector databases like Pinecone or Weaviate because it's much simpler — I get vector search as a native PostgreSQL extension. For a fresher project, this eliminates operational complexity while still being production-capable. pgvector supports exact and approximate nearest neighbor search using ivfflat indexes."

**sentence-transformers (all-MiniLM-L6-v2):**
> "I used a local embedding model instead of OpenAI's embedding API to keep costs at zero. all-MiniLM-L6-v2 is only 80MB, produces 384-dimensional vectors, and scores excellently on the SBERT benchmark. It runs in under 10ms per embedding on CPU."

**Streamlit:**
> "Streamlit lets me build a professional multi-page web app entirely in Python. I can focus on the AI logic rather than writing React or HTML. It's also what most AI/ML teams use for internal tools and demos."

---

## 3. Self-Healing Explanation (Most impressive part!)

**What to say:**
> "The self-healing mechanism is the core innovation of this project. Traditional RAG systems give the same poor answer every time negative feedback is received. My system actively learns from that signal."

**Explain the 4 steps:**

1. **DIAGNOSE:** "When a user clicks 👎, I analyze: Was the similarity score low? Was too little context retrieved? Was the answer too vague? I score the severity — low, medium, or high."

2. **EXPAND:** "For low similarity, I apply query expansion — generating alternative phrasings of the question using domain-specific medical device vocabulary. For example, if '510k' had low similarity, I also try 'premarket notification substantial equivalence predicate device.'"

3. **RE-RETRIEVE:** "I re-run similarity search with a lower threshold and the expanded queries, collecting a larger, potentially more relevant set of chunks."

4. **REGENERATE:** "I re-generate the answer with an enhanced prompt that explicitly asks for specific CFR sections, timelines, and practical guidance — forcing more detail out of the LLM."

**Analogy to use:**
> "Think of it like a student who gets a test question wrong, reads the textbook more carefully, then re-answers with better knowledge. The system gets smarter with each negative feedback."

---

## 4. Dashboard Design Choices

> "I designed the dashboard to be immediately impressive — dark mode with a purple/blue gradient theme using the Inter font from Google Fonts. Every metric has hover animations."

**Key design decisions:**
- **Gauge chart for accuracy:** "Shows the current accuracy score visually. The threshold line at 85% gives instant context — are we above or below target?"
- **Dual-axis time series:** "Query volume bars + response time line on the same chart shows correlation between load and performance."
- **Category heatmap:** "Color-coded by accuracy — red to green — so you can instantly spot which FDA regulatory areas need more documents."
- **Self-healing showcase:** "The before/after case studies at the bottom demonstrate the system's learning in a tangible, compelling way."

---

## 5. Challenges Faced

**Challenge 1: pgvector batch inserts**
> "psycopg2 requires the embedding list to be cast as PostgreSQL vector type using `%s::vector`. I had to use `execute_values` with a custom template for batch inserts. This was tricky because the standard approach for arrays doesn't work for vector types."

**Challenge 2: Chunking strategy**
> "Naive fixed-size chunking loses meaning at boundaries. I implemented overlapping chunks — each chunk shares 50 words with the next — so a key sentence that spans two chunks isn't lost."

**Challenge 3: Context length management**
> "The LLM has a maximum context length. I implemented a progressive context truncation — adding chunks until we reach the limit, then stopping. This ensures the prompt never exceeds token limits."

**Challenge 4: Query expansion without an LLM**
> "For query expansion in self-healing, I couldn't use an LLM call (that would be expensive and circular). So I built a domain-specific keyword map — FDA regulatory terms mapped to their synonyms and related phrases. Simple but effective."

---

## 6. Future Improvements

> "If I had more time, I'd add:"

1. **BM25 + Hybrid Search:** "Combine keyword search (BM25) with vector search for better precision on specific FDA section numbers."

2. **RAGAS Evaluation:** "Integrate RAGAS framework to automatically evaluate answer faithfulness, relevance, and context recall rather than relying on manual feedback."

3. **Streaming responses:** "Implement streaming generation so users see answers word-by-word instead of waiting for the full response."

4. **Query suggestions:** "Auto-complete based on past queries — helps guide users toward questions the system can answer well."

5. **Export analytics:** "CSV/PDF export of the dashboard for regulatory affairs team reports."

---

## 7. Key Learnings

> "Building this taught me several important lessons:"

1. **Vector similarity ≠ perfect retrieval:** "High cosine similarity doesn't always mean the chunk answers the question. The self-healing mechanism exists precisely because retrieval can fail."

2. **Prompt engineering matters enormously:** "The same LLM with a vague prompt gives generic answers. With a specific, well-structured prompt — including instructions on format and what NOT to do — answers are dramatically better."

3. **Embeddings encode meaning, not keywords:** "I expected 'GMP' and '21 CFR Part 820' to have low similarity. They actually score 0.82+ because both embed in the 'manufacturing quality' semantic region."

4. **Database design is critical:** "I added the `healing_log` table later as an afterthought and had to migrate. Always think about observability and logging upfront."

5. **Demo data is essential:** "Without seed data, the dashboard looks empty and unimpressive. I built the seed data SQL as a first-class feature, not an afterthought."

---

## 8. Quick One-Liners for Common Questions

| Question | Answer |
|----------|--------|
| "What's RAG?" | "Retrieval-Augmented Generation — instead of the LLM relying on training data alone, we retrieve relevant documents and include them as context." |
| "Why not just use ChatGPT?" | "ChatGPT can't access your private FDA documents and may hallucinate regulations. RAG grounds answers in your actual documents." |
| "What is pgvector?" | "A PostgreSQL extension that adds a vector data type and cosine similarity operators, enabling semantic search without a dedicated vector database." |
| "What's an embedding?" | "A list of numbers (vector) that represents the meaning of text. Similar texts have similar vectors, so we can find related documents mathematically." |
| "Why chunking?" | "LLMs have a context window limit. Also, smaller focused chunks give more precise retrieval than whole documents." |
| "How accurate is it?" | "With feedback, we track real accuracy. Target: 85%+ positive ratings." |

---

## 9. Numbers to Remember

- **Embedding dimensions:** 384 (all-MiniLM-L6-v2)
- **Model size:** ~90MB (runs locally, no API)
- **Chunk size:** 500 words with 50-word overlap
- **Default retrieval:** Top-5 chunks
- **Similarity threshold:** 0.3 (30%)
- **DB tables:** 5 (documents, chunks, queries, feedback, healing_log)
- **pgvector index:** ivfflat with 100 lists
