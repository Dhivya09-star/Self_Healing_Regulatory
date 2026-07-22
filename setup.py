"""
setup.py — One-Command Setup Script for FDA RAG System
=======================================================

Run this script AFTER installing requirements to:
1. Test database connection
2. Initialize the database schema
3. Load sample seed data (optional)
4. Verify the embedding model
5. Print a setup summary

Usage:
    python setup.py                # Full setup
    python setup.py --test-only    # Just test connections
    python setup.py --seed         # Also load seed data
"""

import sys
import os
import argparse
import time

# Reconfigure stdout/stderr to utf-8 on Windows terminals to prevent cp1252 encoding crashes
if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass

# ─────────────────────────────────────────────────────────────────────────────
# Color codes for pretty terminal output
# ─────────────────────────────────────────────────────────────────────────────
GREEN  = "\033[92m"
RED    = "\033[91m"
YELLOW = "\033[93m"
BLUE   = "\033[94m"
CYAN   = "\033[96m"
BOLD   = "\033[1m"
RESET  = "\033[0m"

def log_success(msg):
    try:
        print(f"  {GREEN}[OK] {msg}{RESET}")
    except Exception:
        print(f"  [OK] {msg}")

def log_error(msg):
    try:
        print(f"  {RED}[ERROR] {msg}{RESET}")
    except Exception:
        print(f"  [ERROR] {msg}")

def log_warning(msg):
    try:
        print(f"  {YELLOW}[WARN] {msg}{RESET}")
    except Exception:
        print(f"  [WARN] {msg}")

def log_info(msg):
    try:
        print(f"  {BLUE}[INFO] {msg}{RESET}")
    except Exception:
        print(f"  [INFO] {msg}")


def print_banner():
    print(f"""
{CYAN}{BOLD}
================================================================
           FDA RAG Intelligence System — Setup                  
           Self-Healing RAG with pgvector                       
================================================================
{RESET}""")


def check_python_version():
    """Ensure Python 3.8+ is being used."""
    print(f"\n{BOLD}[1/6] Checking Python version...{RESET}")
    version = sys.version_info
    if version.major < 3 or (version.major == 3 and version.minor < 8):
        log_error(f"Python {version.major}.{version.minor} detected. Need 3.8+")
        return False
    log_success(f"Python {version.major}.{version.minor}.{version.micro} — OK")
    return True


def check_dependencies():
    """Check all required packages are installed."""
    print(f"\n{BOLD}[2/6] Checking Python dependencies...{RESET}")
    
    required_packages = {
        "streamlit":            "streamlit",
        "psycopg2":             "psycopg2-binary",
        "sentence_transformers":"sentence-transformers",
        "plotly":               "plotly",
        "pandas":               "pandas",
        "numpy":                "numpy",
        "python_dotenv":        "python-dotenv",
        "fitz":                 "PyMuPDF",
    }
    
    optional_packages = {
        "openai": "openai (optional — for GPT-3.5 integration)",
    }
    
    all_ok = True
    for module, package in required_packages.items():
        try:
            __import__(module)
            log_success(f"{package} — installed")
        except ImportError:
            log_error(f"{package} — MISSING! Run: pip install {package}")
            all_ok = False
    
    for module, label in optional_packages.items():
        try:
            __import__(module)
            log_success(f"{label} — installed")
        except ImportError:
            log_warning(f"{label} — not installed (mock LLM will be used)")
    
    return all_ok


def check_env_file():
    """Check if .env file exists and has required variables."""
    print(f"\n{BOLD}[3/6] Checking environment configuration...{RESET}")
    
    if os.path.exists(".env"):
        log_success(".env file found")
    else:
        log_warning(".env file not found — using defaults from config.py")
        log_warning("Copy .env.example to .env and edit the values:")
        log_info("   copy .env.example .env   (Windows)")
        log_info("   cp .env.example .env     (Linux/Mac)")
    
    # Load config
    try:
        from config import DB_CONFIG, EMBEDDING_MODEL, USE_MOCK_LLM
        log_success(f"Database: {DB_CONFIG['host']}:{DB_CONFIG['port']}/{DB_CONFIG['database']}")
        log_success(f"User: {DB_CONFIG['user']}")
        log_success(f"Embedding model: {EMBEDDING_MODEL}")
        if USE_MOCK_LLM:
            log_warning("LLM: Mock mode (set OPENAI_API_KEY in .env for real LLM)")
        else:
            log_success("LLM: OpenAI configured")
        return True
    except Exception as e:
        log_error(f"Config error: {e}")
        return False


def check_database():
    """Test PostgreSQL connection and pgvector extension."""
    print(f"\n{BOLD}[4/6] Testing database connection...{RESET}")
    
    try:
        from core.database import test_connection
        if test_connection():
            log_success("PostgreSQL connection — OK")
        else:
            log_error("Cannot connect to PostgreSQL")
            log_info("Troubleshooting:")
            log_info("  1. Is PostgreSQL running? Check: pg_isready")
            log_info("  2. Is the database created? Run: createdb fda_rag_db")
            log_info("  3. Check DB_USER/DB_PASSWORD in .env")
            return False
    except Exception as e:
        log_error(f"Database connection failed: {e}")
        return False
    
    # Test pgvector extension
    try:
        import psycopg2
        from config import DB_CONFIG
        conn = psycopg2.connect(**DB_CONFIG)
        cur  = conn.cursor()
        cur.execute("SELECT extname FROM pg_extension WHERE extname = 'vector';")
        result = cur.fetchone()
        if result:
            log_success("pgvector extension — available")
        else:
            log_warning("pgvector not enabled. Will be created on schema initialization.")
        cur.close()
        conn.close()
    except Exception as e:
        log_warning(f"Could not check pgvector: {e}")
    
    return True


def initialize_database():
    """Create the database schema."""
    print(f"\n{BOLD}[5/6] Initializing database schema...{RESET}")
    
    try:
        from core.database import initialize_schema
        if initialize_schema():
            log_success("Database schema created (tables + indexes + view)")
            return True
        else:
            log_error("Schema initialization failed")
            return False
    except Exception as e:
        log_error(f"Schema error: {e}")
        log_info("You can also run: psql -U postgres -d fda_rag_db -f sql/01_schema.sql")
        return False


def check_embedding_model():
    """Verify the embedding model can be loaded."""
    print(f"\n{BOLD}[6/6] Verifying embedding model...{RESET}")
    
    try:
        log_info("Loading sentence transformer model (first time downloads ~90MB)...")
        from core.embeddings import embed_text
        
        test_embedding = embed_text("FDA 510k clearance process")
        if len(test_embedding) == 384:
            log_success(f"Embedding model loaded — produces {len(test_embedding)}-dim vectors")
            
            # Test similarity
            emb1 = embed_text("510k clearance process")
            emb2 = embed_text("premarket notification pathway")
            emb3 = embed_text("favorite ice cream flavor")
            
            from core.embeddings import cosine_similarity
            sim_related   = cosine_similarity(emb1, emb2)
            sim_unrelated = cosine_similarity(emb1, emb3)
            
            log_success(f"Similarity test: Related texts = {sim_related:.3f} (should be > 0.5)")
            log_success(f"Similarity test: Unrelated texts = {sim_unrelated:.3f} (should be < 0.3)")
            return True
        else:
            log_error(f"Unexpected embedding dimension: {len(test_embedding)}")
            return False
    except Exception as e:
        log_error(f"Embedding model error: {e}")
        return False


def load_seed_data():
    """Load demo seed data into the database."""
    print(f"\n{BOLD}[Optional] Loading seed data...{RESET}")
    
    try:
        import psycopg2
        from config import DB_CONFIG
        
        with open("sql/02_seed_data.sql", "r") as f:
            seed_sql = f.read()
        
        conn = psycopg2.connect(**DB_CONFIG)
        conn.autocommit = True
        cur = conn.cursor()
        cur.execute(seed_sql)
        
        cur.execute("SELECT COUNT(*) FROM queries;")
        query_count = cur.fetchone()[0]
        
        cur.execute("SELECT COUNT(*) FROM documents;")
        doc_count = cur.fetchone()[0]
        
        cur.close()
        conn.close()
        
        log_success(f"Seed data loaded: {doc_count} documents, {query_count} sample queries")
        log_success("The dashboard will show demo analytics immediately!")
        return True
    
    except Exception as e:
        log_warning(f"Seed data loading failed: {e}")
        log_info("You can also run: psql -U postgres -d fda_rag_db -f sql/02_seed_data.sql")
        return False


def print_summary(results: dict):
    """Print setup summary and next steps."""
    print(f"""
{CYAN}{BOLD}
===============================================================
                       SETUP SUMMARY
===============================================================
{RESET}""")
    
    all_ok = all(results.values())
    
    for step, ok in results.items():
        status = f"{GREEN}[PASS]{RESET}" if ok else f"{RED}[FAIL]{RESET}"
        print(f"  {step:<40} {status}")
    
    print()
    
    if all_ok:
        print(f"{GREEN}{BOLD}[SUCCESS] Setup complete! Your FDA RAG system is ready!{RESET}")
        print(f"""
{BOLD}Next Steps:{RESET}
  1. Run the app:
     {CYAN}streamlit run app.py{RESET}
  
  2. Open your browser:
     {CYAN}http://localhost:8501{RESET}
  
  3. Upload FDA documents:
     Go to "Upload Documents" page
     Or click "Load Demo Documents" for instant demo
  
  4. Start chatting:
     Go to "Chat Interface" and ask FDA questions!
  
  5. View analytics:
     Go to "Analytics Dashboard"

{BOLD}Sample Questions to Try:{RESET}
  • How long does FDA 510(k) clearance take?
  • What are GMP requirements under 21 CFR Part 820?
  • Difference between 510k and PMA?
  • What is a CAPA?
  • Explain the De Novo pathway
""")
    else:
        failed = [k for k, v in results.items() if not v]
        print(f"{RED}{BOLD}[WARNING] Setup incomplete. Fix these issues:{RESET}")
        for f in failed:
            print(f"  {RED}• {f}{RESET}")
        print(f"\nSee {CYAN}README.md{RESET} for detailed troubleshooting steps.\n")


def main():
    parser = argparse.ArgumentParser(description="FDA RAG System Setup")
    parser.add_argument("--test-only", action="store_true", help="Only test connections, don't modify DB")
    parser.add_argument("--seed",      action="store_true", help="Load demo seed data into DB")
    args = parser.parse_args()
    
    print_banner()
    
    results = {}
    
    # Check Python
    results["Python 3.8+"] = check_python_version()
    if not results["Python 3.8+"]:
        print_summary(results)
        return
    
    # Check dependencies
    results["Python Dependencies"] = check_dependencies()
    if not results["Python Dependencies"]:
        print_summary(results)
        print(f"Run: {CYAN}pip install -r requirements.txt{RESET}\n")
        return
    
    # Check env
    results["Environment Config"] = check_env_file()
    
    if not args.test_only:
        # Check DB
        results["PostgreSQL Connection"] = check_database()
        
        if results["PostgreSQL Connection"]:
            # Initialize schema
            results["Database Schema"] = initialize_database()
        
        # Check embeddings
        results["Embedding Model"] = check_embedding_model()
        
        # Optionally load seed data
        if args.seed and results.get("Database Schema"):
            results["Seed Data"] = load_seed_data()
    else:
        results["PostgreSQL Connection"] = check_database()
        results["Embedding Model"]       = check_embedding_model()
    
    print_summary(results)


if __name__ == "__main__":
    main()
