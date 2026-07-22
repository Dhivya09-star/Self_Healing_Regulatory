# FDA RAG Intelligence System 🏥

> A self-healing Retrieval-Augmented Generation (RAG) system for FDA regulatory intelligence, built with PostgreSQL + pgvector, sentence-transformers, and Streamlit.

---

## 📋 Table of Contents
1. [What Does This System Do?](#what-does-this-system-do)
2. [System Architecture](#system-architecture)
3. [Installation Instructions](#installation-instructions)
4. [Running the Application](#running-the-application)
5. [Using the Application](#using-the-application)
6. [Self-Healing Mechanism](#self-healing-mechanism)
7. [Troubleshooting](#troubleshooting)

---

## What Does This System Do?

This system lets you:
1. **Upload FDA regulatory PDFs** (guidance documents, CFR regulations, etc.)
2. **Ask natural language questions** like "How long does 510(k) clearance take?"
3. **Get precise, sourced answers** based on your uploaded documents
4. **Rate answers** 👍/👎 to trigger the self-healing mechanism
5. **View analytics** on a beautiful real-time dashboard

**Core Technology — RAG (Retrieval-Augmented Generation):**
```
Your Question → [Embedding Model] → Vector → [PostgreSQL/pgvector] → Relevant Chunks → [LLM] → Answer
```

---

## System Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                 FDA RAG INTELLIGENCE SYSTEM                      │
│                                                                   │
│  Streamlit UI (app.py + pages/)                                  │
│  ├── 🏠 Home Page (app.py)                                       │
│  ├── 💬 Chat Interface (pages/01_Chat.py)                        │
│  ├── 📂 Upload Documents (pages/02_Upload.py)                    │
│  └── 📊 Analytics Dashboard (pages/03_Dashboard.py)              │
│                                                                   │
│  Core Engine (core/)                                             │
│  ├── database.py    → PostgreSQL + pgvector operations           │
│  ├── embeddings.py  → all-MiniLM-L6-v2 (384-dim vectors)        │
│  ├── ingestion.py   → PDF → chunks → embeddings → DB            │
│  ├── retrieval.py   → cosine similarity search                   │
│  ├── generation.py  → OpenAI GPT-3.5 or smart fallback          │
│  └── self_healing.py → diagnosis + query expansion + re-generation│
│                                                                   │
│  Database (PostgreSQL 15+ with pgvector)                         │
│  ├── documents   → uploaded PDF metadata                         │
│  ├── chunks      → text chunks + 384-dim embeddings             │
│  ├── queries     → query log with embeddings                     │
│  ├── feedback    → 👍/👎 ratings                                 │
│  └── healing_log → self-healing events                           │
└─────────────────────────────────────────────────────────────────┘
```

---

## Installation Instructions

### Step 1: Install PostgreSQL

**Windows:**
1. Download PostgreSQL 15+ from: https://www.postgresql.org/download/windows/
2. Run the installer. Remember the password you set for the `postgres` user.
3. Open "SQL Shell (psql)" from the Start Menu.

**Verify installation:**
```bash
psql --version
# Should show: psql (PostgreSQL) 15.x or higher
```

---

### Step 2: Enable pgvector Extension

pgvector lets PostgreSQL store and search vector embeddings.

**Install pgvector:**

Option A — Using pgvector installer (Windows):
1. Download from: https://github.com/pgvector/pgvector/releases
2. Run the installer

Option B — Using pip (easier):
```bash
# pgvector is also handled automatically by the schema SQL
# The SQL has: CREATE EXTENSION IF NOT EXISTS vector;
```

**Create the database:**
```sql
-- In psql shell:
CREATE DATABASE fda_rag_db;
\c fda_rag_db
CREATE EXTENSION IF NOT EXISTS vector;
\q
```

Or from command line:
```bash
createdb -U postgres fda_rag_db
psql -U postgres -d fda_rag_db -c "CREATE EXTENSION IF NOT EXISTS vector;"
```

---

### Step 3: Set Up Python Virtual Environment

Always use a virtual environment to keep dependencies isolated:

```bash
# Navigate to project directory
cd C:\path\to\fda-rag-system

# Create virtual environment
python -m venv venv

# Activate it (Windows Command Prompt)
venv\Scripts\activate.bat

# Activate it (Windows PowerShell)
venv\Scripts\Activate.ps1

# You should see (venv) at the start of your prompt
```

---

### Step 4: Install Dependencies

```bash
# Make sure your virtual environment is active first!
pip install -r requirements.txt
```

This installs:
- **streamlit** — Web app framework
- **psycopg2-binary** — PostgreSQL driver
- **sentence-transformers** — Embedding model (downloads ~90MB on first run)
- **PyMuPDF** — PDF text extraction
- **pandas, plotly** — Dashboard charts

⏱️ This takes **3-5 minutes** depending on internet speed.

---

### Step 5: Configure Environment Variables

```bash
# Copy the template
copy .env.example .env    # Windows
cp .env.example .env      # Linux/Mac

# Edit with your settings
notepad .env              # Windows
```

Edit `.env`:
```env
DB_HOST=localhost
DB_PORT=5432
DB_NAME=fda_rag_db
DB_USER=postgres
DB_PASSWORD=your_actual_password

# Optional: Add OpenAI key for real LLM (leave empty for mock mode)
OPENAI_API_KEY=sk-...
```

---

### Step 6: Initialize the Database Schema

**Option A — Using setup.py (recommended):**
```bash
python setup.py
```

**Option B — Manual SQL:**
```bash
psql -U postgres -d fda_rag_db -f sql/01_schema.sql
```

**Option C — Load demo data too:**
```bash
python setup.py --seed
# OR
psql -U postgres -d fda_rag_db -f sql/01_schema.sql
psql -U postgres -d fda_rag_db -f sql/02_seed_data.sql
```

---

### Step 7: Run the Application

```bash
# Make sure virtual environment is active
streamlit run app.py
```

The browser opens automatically at **http://localhost:8501**

---

### Step 8: Access the Dashboard

Navigate between pages using the **left sidebar**:
- **🏠 Home** — Overview, architecture, sample questions
- **📂 Upload Documents** — Upload FDA PDFs + add demo data
- **💬 Chat Interface** — Ask FDA regulatory questions
- **📊 Analytics Dashboard** — Metrics, charts, self-healing stats

**For a quick demo without PDFs:**
1. Go to "📂 Upload Documents"
2. Click **"📥 Load Demo Documents"** in the sidebar
3. Go to "💬 Chat" and ask questions!

---

## Troubleshooting

### ❌ "psycopg2.OperationalError: could not connect to server"
```
Solution:
1. Check PostgreSQL is running: pg_isready
2. Verify credentials in .env match your PostgreSQL setup
3. Try: psql -U postgres -h localhost -d fda_rag_db
```

### ❌ "Extension 'vector' not found"
```
Solution:
1. Install pgvector: https://github.com/pgvector/pgvector
2. Run as superuser: CREATE EXTENSION vector;
3. Ensure you're connected to fda_rag_db database
```

### ❌ "No module named 'fitz'"
```
Solution: pip install PyMuPDF
(fitz is the internal name of the PyMuPDF library)
```

### ❌ "streamlit: command not found"
```
Solution: Make sure your virtual environment is activated:
Windows: venv\Scripts\activate.bat
Then run: streamlit run app.py
```

### ⚠️ "No relevant documents found"
```
Solution: Upload documents first!
Go to Upload page → click "Load Demo Documents"
Or upload real FDA PDFs
```

### ⚠️ Dashboard shows demo data
```
This is normal if:
1. DB not connected, OR
2. You haven't asked any questions yet
Solution: Ask questions in Chat, rate them, then refresh Dashboard
```

---

## Project Structure

```
fda-rag-system/
├── app.py                 ← Main Streamlit app (run this!)
├── config.py              ← All settings
├── setup.py               ← Setup verification script
├── requirements.txt       ← Python packages
├── .env.example           ← Environment template
├── pages/
│   ├── 01_Chat.py         ← Chat interface
│   ├── 02_Upload.py       ← Document upload
│   └── 03_Dashboard.py    ← Analytics
├── core/
│   ├── database.py        ← PostgreSQL operations
│   ├── embeddings.py      ← Sentence transformers
│   ├── ingestion.py       ← PDF → chunks → embeddings
│   ├── retrieval.py       ← Vector search
│   ├── generation.py      ← LLM answer generation
│   └── self_healing.py    ← Self-healing engine
└── sql/
    ├── 01_schema.sql      ← Database tables
    └── 02_seed_data.sql   ← Demo data
```
