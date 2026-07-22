"""
app.py — Main Streamlit Entry Point for FDA RAG Intelligence System
====================================================================

BEGINNER NOTE:
  Streamlit is a Python library that turns Python scripts into web apps.
  When you run `streamlit run app.py`, it starts a web server and opens
  a browser. Every time you change the code, the app auto-reloads!
  
  Multi-page apps in Streamlit:
  - Put pages in a 'pages/' folder
  - They appear automatically in the sidebar
  - Navigate between them like a website
"""

import streamlit as st
from datetime import datetime

# ─────────────────────────────────────────────────────────────────────────────
# Page Configuration (MUST be the first Streamlit command!)
# ─────────────────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="FDA RAG Intelligence System",
    page_icon="⚕️",
    layout="wide",
    initial_sidebar_state="expanded",
    menu_items={
        "Get Help":    None,
        "Report a bug": None,
        "About":       "FDA RAG Intelligence System v1.0 — Built with ❤️ using Streamlit + pgvector",
    }
)

# ─────────────────────────────────────────────────────────────────────────────
# Custom CSS — This is where the magic happens!
# We inject CSS into the page to make it look premium
# ─────────────────────────────────────────────────────────────────────────────
st.markdown("""
<style>
    /* ── Google Fonts ── */
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&family=JetBrains+Mono:wght@400;500&display=swap');

    /* ── Root Variables ── */
    :root {
        --primary:      #4F6EF7;
        --primary-dark: #3B55D4;
        --accent:       #06B6D4;
        --success:      #10B981;
        --warning:      #F59E0B;
        --danger:       #EF4444;
        --bg-dark:      #0F1117;
        --bg-card:      #1A1D2E;
        --bg-hover:     #232640;
        --text-primary: #F1F5F9;
        --text-muted:   #94A3B8;
        --border:       #2D3153;
        --radius:       12px;
        --glow:         0 0 30px rgba(79, 110, 247, 0.15);
    }

    /* ── Global Reset ── */
    html, body, [class*="css"] {
        font-family: 'Inter', -apple-system, sans-serif !important;
        color: var(--text-primary) !important;
    }

    .main { background: var(--bg-dark) !important; }
    .block-container { padding: 2rem 2.5rem !important; max-width: 1400px !important; }

    /* ── Sidebar ── */
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #0D1025 0%, #141828 100%) !important;
        border-right: 1px solid var(--border) !important;
    }
    [data-testid="stSidebar"] .stMarkdown h1,
    [data-testid="stSidebar"] .stMarkdown h2,
    [data-testid="stSidebar"] .stMarkdown h3 {
        color: var(--text-primary) !important;
    }

    /* ── Metric Cards ── */
    [data-testid="stMetric"] {
        background: var(--bg-card) !important;
        border: 1px solid var(--border) !important;
        border-radius: var(--radius) !important;
        padding: 1rem 1.2rem !important;
        transition: all 0.2s ease !important;
        box-shadow: var(--glow) !important;
    }
    [data-testid="stMetric"]:hover {
        border-color: var(--primary) !important;
        transform: translateY(-2px) !important;
    }
    [data-testid="stMetricValue"] {
        font-size: 2rem !important;
        font-weight: 800 !important;
        background: linear-gradient(135deg, var(--primary), var(--accent)) !important;
        -webkit-background-clip: text !important;
        -webkit-text-fill-color: transparent !important;
    }
    [data-testid="stMetricLabel"] {
        color: var(--text-muted) !important;
        font-size: 0.8rem !important;
        font-weight: 500 !important;
        text-transform: uppercase !important;
        letter-spacing: 0.05em !important;
    }

    /* ── Buttons ── */
    .stButton > button {
        background: linear-gradient(135deg, var(--primary), var(--primary-dark)) !important;
        color: white !important;
        border: none !important;
        border-radius: 8px !important;
        font-weight: 600 !important;
        font-family: 'Inter', sans-serif !important;
        transition: all 0.2s ease !important;
        padding: 0.5rem 1.5rem !important;
    }
    .stButton > button:hover {
        transform: translateY(-1px) !important;
        box-shadow: 0 8px 25px rgba(79, 110, 247, 0.4) !important;
    }

    /* ── Input fields ── */
    .stTextInput > div > div > input,
    .stTextArea > div > div > textarea,
    .stSelectbox > div > div > div {
        background: var(--bg-card) !important;
        border: 1px solid var(--border) !important;
        border-radius: 8px !important;
        color: var(--text-primary) !important;
        font-family: 'Inter', sans-serif !important;
    }
    .stTextInput > div > div > input:focus,
    .stTextArea > div > div > textarea:focus {
        border-color: var(--primary) !important;
        box-shadow: 0 0 0 3px rgba(79, 110, 247, 0.15) !important;
    }

    /* ── Cards ── */
    .rag-card {
        background: var(--bg-card);
        border: 1px solid var(--border);
        border-radius: var(--radius);
        padding: 1.5rem;
        margin: 0.75rem 0;
        transition: all 0.2s ease;
    }
    .rag-card:hover { border-color: var(--primary); box-shadow: var(--glow); }

    /* ── Badges ── */
    .badge {
        display: inline-block;
        padding: 0.25rem 0.75rem;
        border-radius: 999px;
        font-size: 0.75rem;
        font-weight: 600;
        letter-spacing: 0.05em;
    }
    .badge-blue   { background: rgba(79,110,247,0.15); color: #818CF8; border: 1px solid rgba(79,110,247,0.3); }
    .badge-green  { background: rgba(16,185,129,0.15); color: #34D399; border: 1px solid rgba(16,185,129,0.3); }
    .badge-yellow { background: rgba(245,158,11,0.15);  color: #FCD34D; border: 1px solid rgba(245,158,11,0.3); }
    .badge-red    { background: rgba(239,68,68,0.15);   color: #FCA5A5; border: 1px solid rgba(239,68,68,0.3); }
    .badge-cyan   { background: rgba(6,182,212,0.15);   color: #67E8F9; border: 1px solid rgba(6,182,212,0.3); }

    /* ── Hero gradient text ── */
    .gradient-text {
        background: linear-gradient(135deg, #4F6EF7 0%, #06B6D4 50%, #818CF8 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        background-clip: text;
        font-weight: 800;
    }

    /* ── Progress bar ── */
    .stProgress > div > div > div {
        background: linear-gradient(90deg, var(--primary), var(--accent)) !important;
        border-radius: 999px !important;
    }

    /* ── Chat messages ── */
    .stChatMessage {
        border-radius: var(--radius) !important;
        border: 1px solid var(--border) !important;
    }

    /* ── Tabs ── */
    .stTabs [data-baseweb="tab-list"] {
        background: var(--bg-card) !important;
        border-radius: 8px !important;
        padding: 4px !important;
    }
    .stTabs [data-baseweb="tab"] {
        color: var(--text-muted) !important;
        border-radius: 6px !important;
    }
    .stTabs [aria-selected="true"] {
        background: var(--primary) !important;
        color: white !important;
    }

    /* ── Expander ── */
    .streamlit-expanderHeader {
        background: var(--bg-card) !important;
        border: 1px solid var(--border) !important;
        border-radius: 8px !important;
    }

    /* ── Hide Streamlit branding ── */
    #MainMenu { visibility: hidden; }
    footer    { visibility: hidden; }
    header    { visibility: hidden; }

    /* ── Scrollbar ── */
    ::-webkit-scrollbar       { width: 6px; height: 6px; }
    ::-webkit-scrollbar-track { background: var(--bg-dark); }
    ::-webkit-scrollbar-thumb { background: var(--border); border-radius: 999px; }
    ::-webkit-scrollbar-thumb:hover { background: var(--primary); }
</style>
""", unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────────────────────
# Sidebar Content
# ─────────────────────────────────────────────────────────────────────────────
with st.sidebar:
    # Logo / Brand
    st.markdown("""
    <div style="text-align:center; padding: 1rem 0 1.5rem 0;">
        <div style="font-size: 3rem; margin-bottom: 0.5rem;">⚕️</div>
        <div style="font-size: 1.1rem; font-weight: 800; 
                    background: linear-gradient(135deg, #4F6EF7, #06B6D4);
                    -webkit-background-clip: text; -webkit-text-fill-color: transparent;">
            FDA RAG Intelligence
        </div>
        <div style="font-size: 0.7rem; color: #94A3B8; margin-top: 0.25rem;">
            v1.0 · Self-Healing System
        </div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("---")
    
    # Navigation hint
    st.markdown("""
    <div style="color: #94A3B8; font-size: 0.75rem; font-weight: 600; 
                text-transform: uppercase; letter-spacing: 0.1em; margin-bottom: 0.5rem;">
        Navigation
    </div>
    """, unsafe_allow_html=True)
    
    st.page_link("app.py",              label="🏠 Home",             )
    st.page_link("pages/01_Chat.py",    label="💬 Chat Interface",   )
    st.page_link("pages/02_Upload.py",  label="📂 Upload Documents", )
    st.page_link("pages/03_Dashboard.py", label="📊 Analytics Dashboard")
    
    st.markdown("---")
    
    # Quick stats in sidebar
    try:
        from core.database import get_analytics_summary
        summary = get_analytics_summary()
        if summary:
            st.markdown("**📊 Quick Stats**")
            cols = st.columns(2)
            cols[0].metric("📄 Docs",    summary.get("total_documents", 0))
            cols[1].metric("💬 Queries", summary.get("total_queries",   0))
            cols[0].metric("✅ Accuracy", f"{summary.get('accuracy_score', 0)}%")
            cols[1].metric("🔧 Healed",  summary.get("total_healed",   0))
    except Exception:
        st.caption("📊 Connect DB to see stats")
    
    st.markdown("---")
    
    # DB Status indicator
    try:
        from core.database import test_connection
        if test_connection():
            st.markdown("""
            <div style="display:flex; align-items:center; gap:0.5rem; 
                        background:rgba(16,185,129,0.1); border:1px solid rgba(16,185,129,0.3);
                        border-radius:8px; padding:0.5rem 0.75rem; font-size:0.8rem;">
                <span style="color:#34D399">●</span> 
                <span style="color:#94A3B8">Database Connected</span>
            </div>
            """, unsafe_allow_html=True)
        else:
            st.markdown("""
            <div style="display:flex; align-items:center; gap:0.5rem;
                        background:rgba(239,68,68,0.1); border:1px solid rgba(239,68,68,0.3);
                        border-radius:8px; padding:0.5rem 0.75rem; font-size:0.8rem;">
                <span style="color:#FCA5A5">●</span>
                <span style="color:#94A3B8">DB Disconnected</span>
            </div>
            """, unsafe_allow_html=True)
    except Exception:
        st.markdown("""
        <div style="display:flex; align-items:center; gap:0.5rem;
                    background:rgba(245,158,11,0.1); border:1px solid rgba(245,158,11,0.3);
                    border-radius:8px; padding:0.5rem 0.75rem; font-size:0.8rem;">
            <span style="color:#FCD34D">●</span>
            <span style="color:#94A3B8">DB Not Configured</span>
        </div>
        """, unsafe_allow_html=True)
    
    st.markdown(f"""
    <div style="color:#4B5563; font-size:0.7rem; text-align:center; margin-top:2rem;">
        {datetime.now().strftime('%B %d, %Y')}
    </div>
    """, unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────────────────────
# Home Page Content
# ─────────────────────────────────────────────────────────────────────────────

# Hero Section
st.markdown("""
<div style="text-align:center; padding: 3rem 0 2rem 0;">
    <div style="font-size:4rem; margin-bottom:1rem;">⚕️</div>
    <h1 style="font-size:3rem; font-weight:800; margin:0; line-height:1.2;">
        <span style="background:linear-gradient(135deg,#4F6EF7,#06B6D4,#818CF8);
                     -webkit-background-clip:text; -webkit-text-fill-color:transparent;">
            FDA RAG Intelligence System
        </span>
    </h1>
    <p style="color:#94A3B8; font-size:1.1rem; margin-top:1rem; max-width:600px; margin-left:auto; margin-right:auto;">
        A self-healing Retrieval-Augmented Generation system for FDA regulatory intelligence.
        Ask questions. Get answers. Watch it learn.
    </p>
</div>
""", unsafe_allow_html=True)

# Feature Cards Row
col1, col2, col3, col4 = st.columns(4)

with col1:
    st.markdown("""
    <div class="rag-card" style="text-align:center; border-color:#4F6EF740;">
        <div style="font-size:2rem; margin-bottom:0.75rem;">🔍</div>
        <div style="font-weight:700; margin-bottom:0.5rem; color:#F1F5F9;">Semantic Search</div>
        <div style="color:#94A3B8; font-size:0.85rem;">
            pgvector-powered vector similarity search across all FDA documents
        </div>
    </div>
    """, unsafe_allow_html=True)

with col2:
    st.markdown("""
    <div class="rag-card" style="text-align:center; border-color:#06B6D440;">
        <div style="font-size:2rem; margin-bottom:0.75rem;">🤖</div>
        <div style="font-weight:700; margin-bottom:0.5rem; color:#F1F5F9;">AI Generation</div>
        <div style="color:#94A3B8; font-size:0.85rem;">
            Context-aware answers grounded in real FDA regulatory documents
        </div>
    </div>
    """, unsafe_allow_html=True)

with col3:
    st.markdown("""
    <div class="rag-card" style="text-align:center; border-color:#10B98140;">
        <div style="font-size:2rem; margin-bottom:0.75rem;">🔧</div>
        <div style="font-weight:700; margin-bottom:0.5rem; color:#F1F5F9;">Self-Healing</div>
        <div style="color:#94A3B8; font-size:0.85rem;">
            Automatically improves poor answers using feedback signals
        </div>
    </div>
    """, unsafe_allow_html=True)

with col4:
    st.markdown("""
    <div class="rag-card" style="text-align:center; border-color:#818CF840;">
        <div style="font-size:2rem; margin-bottom:0.75rem;">📊</div>
        <div style="font-weight:700; margin-bottom:0.5rem; color:#F1F5F9;">Analytics</div>
        <div style="color:#94A3B8; font-size:0.85rem;">
            Real-time dashboard tracking accuracy, trends & system health
        </div>
    </div>
    """, unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)

# Quick Start CTA
st.markdown("""
<div style="background:linear-gradient(135deg, rgba(79,110,247,0.1), rgba(6,182,212,0.1));
            border:1px solid rgba(79,110,247,0.3); border-radius:16px;
            padding:2rem; text-align:center; margin: 1rem 0;">
    <h3 style="color:#F1F5F9; font-weight:700; margin:0 0 0.5rem 0;">🚀 Get Started in 3 Steps</h3>
    <div style="display:flex; justify-content:center; gap:2rem; margin-top:1.5rem; flex-wrap:wrap;">
        <div style="text-align:center;">
            <div style="background:rgba(79,110,247,0.2); border-radius:50%; width:48px; height:48px;
                        display:inline-flex; align-items:center; justify-content:center;
                        font-size:1.2rem; font-weight:700; color:#818CF8; margin-bottom:0.5rem;">1</div>
            <div style="color:#94A3B8; font-size:0.85rem; margin-top:0.25rem;">
                📂 Upload FDA Documents<br><small style="color:#4B5563">Upload PDFs page</small>
            </div>
        </div>
        <div style="color:#4B5563; font-size:2rem; line-height:48px;">→</div>
        <div style="text-align:center;">
            <div style="background:rgba(6,182,212,0.2); border-radius:50%; width:48px; height:48px;
                        display:inline-flex; align-items:center; justify-content:center;
                        font-size:1.2rem; font-weight:700; color:#67E8F9; margin-bottom:0.5rem;">2</div>
            <div style="color:#94A3B8; font-size:0.85rem; margin-top:0.25rem;">
                💬 Ask Your Question<br><small style="color:#4B5563">Chat page</small>
            </div>
        </div>
        <div style="color:#4B5563; font-size:2rem; line-height:48px;">→</div>
        <div style="text-align:center;">
            <div style="background:rgba(16,185,129,0.2); border-radius:50%; width:48px; height:48px;
                        display:inline-flex; align-items:center; justify-content:center;
                        font-size:1.2rem; font-weight:700; color:#34D399; margin-bottom:0.5rem;">3</div>
            <div style="color:#94A3B8; font-size:0.85rem; margin-top:0.25rem;">
                📊 View Analytics<br><small style="color:#4B5563">Dashboard page</small>
            </div>
        </div>
    </div>
</div>
""", unsafe_allow_html=True)

# Architecture Diagram (text-based)
with st.expander("🏗️ System Architecture Overview", expanded=False):
    st.markdown("""
    ```
    ┌─────────────────────────────────────────────────────────────────┐
    │                    FDA RAG INTELLIGENCE SYSTEM                   │
    ├─────────────────────────────────────────────────────────────────┤
    │                                                                   │
    │   USER QUERY                                                      │
    │       │                                                           │
    │       ▼                                                           │
    │  ┌─────────┐    ┌──────────────┐    ┌─────────────────────────┐ │
    │  │Embedding│───▶│ Vector Search│───▶│  Context Assembly       │ │
    │  │  Model  │    │  (pgvector)  │    │  (Top-K chunks)         │ │
    │  │MiniLM-L6│    │  PostgreSQL  │    └────────────┬────────────┘ │
    │  └─────────┘    └──────────────┘                 │              │
    │                                                   ▼              │
    │  ┌─────────────────────────────────────────────────────────┐    │
    │  │                  LLM Generation                          │    │
    │  │          (OpenAI GPT-3.5 / Smart Fallback)              │    │
    │  └───────────────────────────┬─────────────────────────────┘    │
    │                               │                                   │
    │                               ▼                                   │
    │                          ANSWER + SOURCES                        │
    │                               │                                   │
    │                               ▼                                   │
    │  ┌────────────┐    ┌──────────────────────────────────────────┐  │
    │  │  USER 👍👎 │───▶│            SELF-HEALING ENGINE           │  │
    │  └────────────┘    │  • Diagnose: Why was answer poor?        │  │
    │                    │  • Expand: Try rephrased queries          │  │
    │                    │  • Retrieve: Get more/better context      │  │
    │                    │  • Regenerate: Better answer              │  │
    │                    └──────────────────────────────────────────┘  │
    │                                                                   │
    │  TECH STACK: Streamlit + Python + PostgreSQL + pgvector +        │
    │              sentence-transformers + OpenAI (optional)            │
    └─────────────────────────────────────────────────────────────────┘
    ```
    """)

# Sample Questions
st.markdown("""
<h3 style="color:#F1F5F9; font-weight:700; margin:1.5rem 0 1rem 0;">
    💡 Sample Questions You Can Ask
</h3>
""", unsafe_allow_html=True)

sample_questions = [
    ("⏱️", "510(k) Clearance",          "How long does the 510(k) clearance process take?"),
    ("📋", "GMP Requirements",           "What are GMP requirements under 21 CFR Part 820?"),
    ("⚖️", "510k vs PMA",               "What is the difference between 510(k) and PMA?"),
    ("🏥", "Clinical Trials",            "What are the requirements for an IDE application?"),
    ("💊", "Drug Approval",              "How does the NDA submission process work?"),
    ("🔬", "SaMD",                        "How is Software as a Medical Device classified?"),
]

q_cols = st.columns(3)
for i, (icon, category, question) in enumerate(sample_questions):
    with q_cols[i % 3]:
        st.markdown(f"""
        <div class="rag-card" style="cursor:pointer; border-color:#2D3153;">
            <div style="display:flex; align-items:center; gap:0.5rem; margin-bottom:0.5rem;">
                <span style="font-size:1.2rem;">{icon}</span>
                <span class="badge badge-blue">{category}</span>
            </div>
            <div style="color:#CBD5E1; font-size:0.9rem; line-height:1.5;">
                "{question}"
            </div>
        </div>
        """, unsafe_allow_html=True)
