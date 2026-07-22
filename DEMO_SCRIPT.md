# FDA RAG System — 5-Minute Demo Script 🎬

> Follow this script for a confident, impressive demo. Each section is timed.
> Practice 3 times before presenting!

---

## Pre-Demo Setup (Before you start the timer)

```bash
# Ensure app is running
streamlit run app.py

# Verify demo data is loaded (should show 8 documents in Upload page)
# If not: Upload page → sidebar → "Load Demo Documents"
```

**Have these tabs open:**
- Browser: http://localhost:8501
- Terminal showing streamlit logs (minimized)
- INTERVIEW_PREP.md (for backup reference, minimized)

---

## Minute 1: Introduction + Home Page (60 seconds)

**Say:**
> "I'm going to demo my FDA RAG Intelligence System — a self-healing RAG application for FDA regulatory compliance."

**Do:** Show the home page. Point to the feature cards.

> "The system has three core capabilities:"
> "First, **semantic search** — it understands the meaning of your question, not just keywords."
> "Second, **AI-generated answers** grounded in real FDA documents."
> "Third, and most uniquely — **self-healing**. When the system gives a wrong answer, it diagnoses why and improves itself."

**Click** on the Architecture expander and show the ASCII diagram briefly.

> "The tech stack is Streamlit, PostgreSQL with pgvector for vector search, sentence-transformers for embeddings, and Python throughout."

---

## Minute 2: Upload Documents Page (45 seconds)

**Click:** "📂 Upload Documents" in sidebar.

**Say:**
> "Here's where we build the knowledge base. I've pre-loaded 8 FDA regulatory documents — guidance on 510(k), PMA, GMP, clinical trials, and more."

**Show** the documents table — point to the chunk counts.

> "Each document is automatically split into 500-word chunks with overlap, and each chunk gets a 384-dimensional vector embedding. Right now we have over 967 chunks indexed in PostgreSQL."

**Point to a document:**
> "This GMP document alone has 95 chunks — each individually searchable via cosine similarity."

---

## Minute 3: Chat Interface — First Query (75 seconds)

**Click:** "💬 Chat Interface" in sidebar.

**Type and submit:** `How long does FDA 510(k) clearance take?`

**While it's processing, say:**
> "The system is embedding my question as a vector, searching the pgvector index for the most similar document chunks, assembling those chunks as context, and generating an answer."

**When answer appears, say:**
> "Look at the response — it gives specific timelines: 90 days target, 3-6 months typical. These numbers come directly from the uploaded documents."

**Point to the badges:**
> "We can see: it detected this is a '510(k) Clearance' category query, it took about 1.2 seconds, and retrieved 5 chunks."

**Expand Sources:**
> "Here are the exact document excerpts that backed up this answer, with similarity scores showing how relevant each one was."

---

## Minute 4: Self-Healing Demonstration (90 seconds)

**Type and submit:** `What are GMP requirements?`

**When answer appears:** Click 👎 (thumbs down)

> "I'm deliberately rating this as not helpful to trigger self-healing."

**Click:** "🔧 Improve This Answer (Self-Healing)"

**While processing, say:**
> "Watch what happens now. The self-healing engine is:"
> "First, diagnosing why the answer was poor — was similarity low? Was the context insufficient?"
> "Second, expanding the query with domain-specific synonyms — 'GMP' becomes 'quality system regulation 21 CFR 820'"
> "Third, re-retrieving with a lower threshold to cast a wider net"
> "Fourth, regenerating with a more structured prompt demanding specific CFR sections"

**When improved answer appears:**
> "See the difference! The improved answer lists specific CFR sections: §820.30 for Design Controls, §820.100 for CAPA. This is the self-healing mechanism working in real-time."

---

## Minute 5: Analytics Dashboard (45 seconds)

**Click:** "📊 Analytics Dashboard" in sidebar.

**Point to the gauge:**
> "This accuracy gauge shows our real-time performance — 86% of answers rated helpful. The green threshold line is our 85% target."

**Point to the time series:**
> "Query volume over the last 14 days shows healthy growth, and response times are consistent around 1.2 seconds."

**Point to the category heatmap:**
> "The category heatmap shows accuracy by regulatory area — green means high accuracy, red means we need more documents for that topic."

**Point to case studies:**
> "Finally, these self-healing case studies show real before/after examples — that's how we went from a vague answer to a CFR-referenced comprehensive response."

**Closing line:**
> "The system combines standard RAG architecture with a genuinely novel self-healing loop — making it more useful with every negative feedback signal. Thank you!"

---

## Backup Questions & Answers

**"How does it handle a question with no relevant documents?"**
> "The retrieval step returns no chunks above the similarity threshold, and the generation function returns a clear message asking the user to upload relevant documents — no hallucination."

**"What if the user uploads a scanned PDF?"**
> "Currently, PyMuPDF extracts text-layer PDFs. For scanned documents, we'd need to add an OCR step using Tesseract or AWS Textract — that's a planned enhancement."

**"Can it handle multiple languages?"**
> "The current embedding model is optimized for English. For multilingual support, we'd switch to `paraphrase-multilingual-MiniLM-L12-v2` — same architecture, 50+ languages."

**"How do you know the self-healing actually improved the answer?"**
> "We log every healing event in the `healing_log` table with an `improvement_score`. We also track whether the user rates the improved answer better than the original — that's the ultimate validation."

---

## Demo Tips

- ✅ **Speak slowly** — let the system process while you explain the technology
- ✅ **Click feedback buttons** — the interaction is the most impressive part
- ✅ **Have seed data loaded** — empty dashboard looks bad
- ✅ **Use Chrome/Edge** — best Streamlit compatibility
- ❌ **Don't apologize** if it's slow — just say "The model is embedding 384-dimensional vectors for each of the 967 indexed chunks"
- ❌ **Don't upload new PDFs live** — too slow and risky. Use pre-loaded demo data.
