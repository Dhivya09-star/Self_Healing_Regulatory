"""
pages/02_Upload.py — Document Upload & Ingestion
=================================================

BEGINNER NOTE:
  This page lets users upload FDA PDFs and add them to the knowledge base.
  The ingestion pipeline:
    1. Parse the PDF (extract text from pages)
    2. Split text into chunks (500 words with 50-word overlap)
    3. Generate vector embeddings for each chunk
    4. Store everything in PostgreSQL with pgvector
  
  After ingestion, the Chat page can search through these documents!
"""

import streamlit as st
import time
from datetime import datetime

st.set_page_config(
    page_title="Upload — FDA RAG",
    page_icon="📂",
    layout="wide",
)

# Reapply CSS
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap');
:root{--primary:#4F6EF7;--accent:#06B6D4;--success:#10B981;--bg-dark:#0F1117;
      --bg-card:#1A1D2E;--border:#2D3153;--text-primary:#F1F5F9;--text-muted:#94A3B8;--radius:12px;}
html,body,[class*="css"]{font-family:'Inter',sans-serif!important;color:var(--text-primary)!important;}
.main{background:var(--bg-dark)!important;}
.block-container{padding:2rem 2.5rem!important;max-width:1400px!important;}
.stButton>button{background:linear-gradient(135deg,#4F6EF7,#3B55D4)!important;color:#fff!important;
    border:none!important;border-radius:8px!important;font-weight:600!important;transition:all .2s!important;}
.stButton>button:hover{transform:translateY(-1px)!important;box-shadow:0 8px 25px rgba(79,110,247,.4)!important;}
[data-testid="stMetric"]{background:#1A1D2E!important;border:1px solid #2D3153!important;
    border-radius:12px!important;padding:1rem!important;}
[data-testid="stMetricValue"]{font-size:1.5rem!important;font-weight:800!important;
    background:linear-gradient(135deg,#4F6EF7,#06B6D4)!important;
    -webkit-background-clip:text!important;-webkit-text-fill-color:transparent!important;}
#MainMenu,footer,header{visibility:hidden;}
.stProgress>div>div>div{background:linear-gradient(90deg,#4F6EF7,#06B6D4)!important;border-radius:999px!important;}
.stFileUploader{background:#1A1D2E!important;border:2px dashed #2D3153!important;border-radius:12px!important;}
.stSelectbox>div>div>div{background:#1A1D2E!important;border:1px solid #2D3153!important;color:#F1F5F9!important;border-radius:8px!important;}
.stTextInput>div>div>input{background:#1A1D2E!important;border:1px solid #2D3153!important;color:#F1F5F9!important;border-radius:8px!important;}
</style>
""", unsafe_allow_html=True)

try:
    from core.ingestion import ingest_document
    from core.database  import get_all_documents
    from config         import FDA_CATEGORIES
    MODULES_OK = True
except ImportError as e:
    MODULES_OK = False
    IMPORT_ERROR = str(e)

# ─────────────────────────────────────────────────────────────────────────────
# Sidebar
# ─────────────────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("""
    <div style="text-align:center;padding:1rem 0 1.5rem 0;">
        <div style="font-size:2.5rem">📂</div>
        <div style="font-weight:800;font-size:1rem;
                    background:linear-gradient(135deg,#4F6EF7,#06B6D4);
                    -webkit-background-clip:text;-webkit-text-fill-color:transparent;">
            Document Upload
        </div>
    </div>
    """, unsafe_allow_html=True)
    
    st.markdown("""
    **📋 Supported Formats:**
    - PDF files (text-based)
    
    **⚠️ Note:**
    - Scanned image PDFs won't work without OCR
    - Max file size: ~50MB recommended
    
    **🧠 What happens on upload:**
    1. Text extracted from PDF pages
    2. Split into ~500-word chunks
    3. Each chunk embedded (384 vectors)
    4. Stored in PostgreSQL + pgvector
    """)
    
    st.markdown("---")
    
    # Add demo text documents button
    st.markdown("**🌱 No PDFs? Add Demo Data:**")
    if st.button("📥 Load Demo Documents", use_container_width=True, key="load_demo"):
        st.session_state.load_demo = True


# ─────────────────────────────────────────────────────────────────────────────
# Page Header
# ─────────────────────────────────────────────────────────────────────────────
st.markdown("""
<h1 style="font-size:2rem;font-weight:800;margin-bottom:0.25rem;">
    📂 <span style="background:linear-gradient(135deg,#4F6EF7,#06B6D4);
                    -webkit-background-clip:text;-webkit-text-fill-color:transparent;">
        Document Upload & Ingestion
    </span>
</h1>
<p style="color:#94A3B8;margin-bottom:1.5rem;">
    Upload FDA regulatory PDFs to build your knowledge base · Supports batch uploads
</p>
""", unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────────────────────
# Demo Document Loader
# ─────────────────────────────────────────────────────────────────────────────
if st.session_state.get("load_demo"):
    st.session_state.load_demo = False
    
    # FDA regulatory content as text documents
    demo_docs = {
        "510k_guidance.txt": {
            "title": "510(k) Premarket Notification — FDA Guidance",
            "category": "510(k) Clearance",
            "content": """
510(k) PREMARKET NOTIFICATION — COMPLETE GUIDANCE

OVERVIEW:
A 510(k) is a premarket submission made to FDA to demonstrate that the device to be marketed 
is safe and effective by proving substantial equivalence to a legally marketed device (predicate device).

ELIGIBILITY:
A device requires a 510(k) if it is Class II or if it is Class I but FDA has determined 
that a 510(k) is necessary. Class III devices cannot use the 510(k) pathway unless they 
have been downclassified.

SUBSTANTIAL EQUIVALENCE:
A device is substantially equivalent when compared to a predicate if it:
1. Has the same intended use as the predicate; AND
2. Has the same technological characteristics as the predicate; OR
3. Has different technological characteristics that do not raise different questions of safety 
   and effectiveness AND the information submitted demonstrates the device is as safe and 
   effective as the legally marketed device.

TIMELINE:
FDA has a 90-day review clock for 510(k) submissions from the date of receipt.
In practice, most 510(k)s take 3-6 months due to additional information requests (AI letters).
Average FDA review time in 2022: approximately 117 calendar days.
Traditional 510(k): 90-day review goal
Abbreviated 510(k): 90-day review goal
Special 510(k): 30-day review goal

FEES (FY 2024):
Standard Fee: $21,445
Small Business Fee: $5,361 (75% discount for qualifying small businesses)
Fee waiver: Available for first-time small business submitters

SUBMISSION COMPONENTS:
1. Cover letter
2. Table of contents
3. Device description (indications for use)
4. Substantial equivalence discussion
5. Comparison of device with predicate
6. Performance testing (bench, animal, clinical if needed)
7. Labeling (proposed labeling)
8. 510(k) summary or statement
9. Financial certification or disclosure statement

PREDICATE DEVICE:
A predicate device is a device that was legally marketed in the United States:
- Before May 28, 1976 (preamendments device); OR
- Cleared through the 510(k) process; OR
- Reclassified from Class III to Class I or II
The sponsor must establish that the new device is substantially equivalent to the predicate.

DE NOVO PATHWAY:
If no appropriate predicate exists and the device is low-to-moderate risk, 
consider the De Novo classification request pathway. FDA review time: 150 days statutory.

POST-CLEARANCE REQUIREMENTS:
After 510(k) clearance:
- Annual MDR (Medical Device Report) submissions if adverse events occur
- Registration and listing with FDA
- QSR compliance (21 CFR Part 820)
- Labeling compliance
"""
        },
        "gmp_requirements.txt": {
            "title": "Good Manufacturing Practice — 21 CFR Part 820",
            "category": "GMP / Quality Systems",
            "content": """
GOOD MANUFACTURING PRACTICE (GMP) REQUIREMENTS — 21 CFR PART 820

OVERVIEW:
The Quality System Regulation (QSR) at 21 CFR Part 820 sets the GMP requirements 
for medical device manufacturers. These requirements ensure that finished devices 
are safe and effective and that the manufacturing process is in control.

SCOPE:
Applies to manufacturers of devices intended for human use that are required to 
register with FDA under 21 CFR Part 807.

KEY SECTIONS:

§820.20 — MANAGEMENT RESPONSIBILITY:
- Establish quality policy
- Define organizational structure
- Ensure resources are adequate
- Conduct management reviews
- Appoint a quality assurance manager

§820.30 — DESIGN CONTROLS:
Design controls are required for Class II and III devices, and Class I devices 
with significant risk or that are automated with software.
Required elements:
1. Design and development planning
2. Design input (functional, performance, safety requirements)
3. Design output (drawings, specifications, manufacturing procedures)
4. Design review (formal, documented reviews at each stage)
5. Design verification (confirmation that output meets input requirements)
6. Design validation (confirmation that device meets user needs)
7. Design transfer (translation to production specifications)
8. Design changes (document and review all changes)
9. Design history file (DHF) — contains design control records

§820.50 — PURCHASING CONTROLS:
- Maintain approved supplier list
- Define requirements for products/services purchased
- Evaluate and select suppliers based on ability to meet requirements
- Re-evaluate suppliers periodically

§820.65 — TRACEABILITY:
Required for implantable devices. Must identify devices by lot/batch number 
and trace from components to finished device.

§820.80 — RECEIVING, IN-PROCESS, AND FINISHED DEVICE ACCEPTANCE:
- Incoming inspection of materials
- In-process testing and inspection
- Final acceptance testing before release
- All acceptance activities must be documented

§820.100 — CORRECTIVE AND PREVENTIVE ACTION (CAPA):
Most critical QSR requirement. Requirements:
1. Analyze data sources to identify existing or potential nonconformities
2. Investigate the root cause of nonconformities
3. Identify corrective and preventive actions needed
4. Verify/validate effectiveness of corrective actions
5. Implement corrective actions
6. Disseminate information to affected parties
7. Document all CAPA activities

§820.120 — DEVICE LABELING:
- Labels must be legible and affixed to device
- Labels must be correct for device (labeling controls)
- Storage and issuance controls for labeling

§820.180 — DEVICE HISTORY RECORD (DHR):
For each manufactured device lot/batch:
- Date manufactured
- Quantity manufactured
- Quantity released for distribution
- Acceptance records showing device meets acceptance criteria
- Label used for each production unit
- Device identification and control number

FDA INSPECTIONS:
FDA inspects device manufacturers using Quality System Inspection Technique (QSIT).
Inspectors focus on 4 subsystems: CAPA, Design Controls, Production/Process Controls, Records/Documents.
Form 483: Issued after inspection listing observations of apparent violations.
Warning Letter: Formal regulatory action for significant violations.
"""
        },
        "pma_process.txt": {
            "title": "PMA — Premarket Approval Process",
            "category": "PMA Approval",
            "content": """
PREMARKET APPROVAL (PMA) — COMPLETE PROCESS GUIDE

WHAT IS PMA?
Premarket Approval (PMA) is the most stringent type of device marketing application 
required by FDA. PMA is required for Class III devices — those that support or sustain 
human life, are of substantial importance in preventing impairment of human health, 
or present a potential, unreasonable risk of illness or injury.

WHEN IS PMA REQUIRED?
Class III devices require PMA unless they were legally marketed before May 28, 1976 
(preamendments device) or have been reclassified. Examples include:
- Pacemakers and defibrillators
- Heart valves
- Deep brain stimulators
- Cochlear implants
- Total artificial hearts

CLINICAL EVIDENCE REQUIREMENTS:
PMA requires valid scientific evidence, typically from well-controlled clinical investigations,
that the device is safe and effective. FDA evaluates:
1. Risk-benefit analysis
2. Alternative treatments
3. Overall data quality and quantity

STANDARD PMA COMPONENTS:
1. Technical sections (device description, manufacturing info, performance testing)
2. Clinical section (clinical protocols, study data, analysis)
3. Proposed labeling
4. Environmental assessment
5. Financial disclosure
6. Required certifications

PMA TIMELINE:
FDA has 180 days to review a PMA (statutory timeline).
In practice, most PMAs take longer due to major and minor deficiencies.
Average total time from submission to approval: 12-36 months.
Breakdown:
- Review: 180 days statutory
- Advisory panel meeting: Often required for novel technologies
- Additional clinical data: May extend by 1-2 years
- Multiple rounds of questions/answers

PMA FEES (FY 2024):
Standard fee: $422,493
Small business fee: $105,623 (75% discount)

PANEL MEETING:
FDA advisory panels (committees of experts) review complex PMAs.
The panel provides recommendations on approvability, often including conditions.
Panel recommendations are not binding, but FDA usually follows them.

CONDITIONAL APPROVAL:
FDA may approve a PMA with post-approval conditions:
- Post-approval studies (PAS) to collect additional data
- Annual reports on device performance
- Labeling changes
- Manufacturing process validation

SUPPLEMENTS:
Changes to an approved PMA require a PMA Supplement:
- Panel Track Supplement: Major changes (often requires new clinical data)
- 180-Day Supplement: Significant changes
- Real-Time Supplement: Minor changes (30-day review)
- Special PMA Supplement: Changes for well-understood modifications

COMPARISON: 510(k) vs PMA
Feature       | 510(k)               | PMA
Device Class  | Class I, II          | Class III
Basis         | Substantial Equiv.   | Clinical Safety/Efficacy
Clinical Data | Usually not required | Required
Timeline      | 90-180 days          | 1-3+ years
FDA Fee       | ~$21,000             | ~$422,000
Post-market   | Basic MDRs           | Annual reports + studies
"""
        },
    }
    
    try:
        from core.ingestion import ingest_text_document
        
        progress_bar = st.progress(0, text="Loading demo documents...")
        success_count = 0
        
        for i, (fname, doc_info) in enumerate(demo_docs.items()):
            progress_bar.progress((i + 1) / len(demo_docs), text=f"Loading: {doc_info['title']}...")
            result = ingest_text_document(
                content  = doc_info["content"].strip(),
                filename = fname,
                title    = doc_info["title"],
                category = doc_info["category"],
            )
            if result["success"]:
                success_count += 1
        
        progress_bar.progress(1.0, text="✅ Demo documents loaded!")
        st.success(f"✅ Loaded {success_count}/{len(demo_docs)} demo documents! Go to Chat to ask questions.")
        time.sleep(1)
        st.rerun()
    
    except Exception as e:
        st.error(f"❌ Failed to load demo documents: {e}")


# ─────────────────────────────────────────────────────────────────────────────
# Upload Form
# ─────────────────────────────────────────────────────────────────────────────
st.markdown("""
<div style="background:#1A1D2E;border:1px solid #2D3153;border-radius:12px;padding:1.5rem;margin-bottom:1.5rem;">
    <h3 style="color:#F1F5F9;margin:0 0 1rem 0;font-weight:700;">📤 Upload New Documents</h3>
""", unsafe_allow_html=True)

upload_col, meta_col = st.columns([2, 1])

with upload_col:
    uploaded_files = st.file_uploader(
        "Choose PDF files",
        type=["pdf"],
        accept_multiple_files=True,
        label_visibility="collapsed",
        help="Upload one or more FDA guidance PDF documents",
    )

with meta_col:
    st.markdown("**Document Metadata:**")
    doc_category = st.selectbox(
        "FDA Category",
        options=FDA_CATEGORIES if MODULES_OK else ["General Regulatory"],
        index=9,
    )
    doc_title_prefix = st.text_input(
        "Title Prefix (optional)",
        placeholder="e.g., 'FDA 2024 —'",
        help="Will be prepended to the filename as title",
    )

st.markdown("</div>", unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────────────────────
# Ingestion Processing
# ─────────────────────────────────────────────────────────────────────────────
if uploaded_files:
    st.markdown(f"""
    <div style="background:rgba(79,110,247,.1);border:1px solid rgba(79,110,247,.3);
                border-radius:8px;padding:0.75rem 1rem;margin-bottom:1rem;">
        📄 <strong style="color:#818CF8;">{len(uploaded_files)} file(s) selected</strong>
        <span style="color:#94A3B8;"> — Click "Ingest Documents" to process</span>
    </div>
    """, unsafe_allow_html=True)
    
    # Show selected files
    for f in uploaded_files:
        size_kb = len(f.getvalue()) // 1024
        st.markdown(f"""
        <div style="display:flex;align-items:center;gap:0.75rem;padding:0.5rem 0;
                    border-bottom:1px solid #1E2235;font-size:0.85rem;">
            <span>📄</span>
            <span style="color:#CBD5E1;flex:1;">{f.name}</span>
            <span style="color:#94A3B8;">{size_kb:,} KB</span>
            <span style="background:rgba(16,185,129,.15);color:#34D399;
                         padding:0.1rem 0.5rem;border-radius:999px;font-size:0.75rem;">
                PDF
            </span>
        </div>
        """, unsafe_allow_html=True)
    
    st.markdown("<br>", unsafe_allow_html=True)
    
    ingest_btn = st.button(
        f"🚀 Ingest {len(uploaded_files)} Document(s)", 
        use_container_width=False,
        type="primary",
    )
    
    if ingest_btn:
        if not MODULES_OK:
            st.error(f"Cannot ingest: {IMPORT_ERROR}")
        else:
            results_summary = []
            
            for file_idx, uploaded_file in enumerate(uploaded_files):
                # Generate title
                base_name  = uploaded_file.name.replace(".pdf", "").replace("_", " ").title()
                doc_title  = f"{doc_title_prefix} {base_name}".strip() if doc_title_prefix else base_name
                
                st.markdown(f"""
                <div style="background:#0F1117;border:1px solid #1E2235;border-radius:8px;
                            padding:1rem;margin-bottom:1rem;">
                    <div style="font-weight:600;color:#CBD5E1;margin-bottom:0.75rem;">
                        📄 Processing: {uploaded_file.name}
                    </div>
                """, unsafe_allow_html=True)
                
                # Progress tracking
                progress_placeholder = st.empty()
                status_placeholder   = st.empty()
                
                steps = [
                    "📄 Extracting text from PDF...",
                    "✂️ Splitting into chunks...",
                    "🧠 Generating embeddings...",
                    "💾 Saving to database...",
                    "✅ Complete!",
                ]
                
                def progress_callback(step, total, message):
                    progress_placeholder.progress(step / total, text=message)
                    status_placeholder.markdown(
                        f"<div style='color:#94A3B8;font-size:0.8rem;'>{message}</div>",
                        unsafe_allow_html=True
                    )
                
                uploaded_file.seek(0)
                result = ingest_document(
                    uploaded_file     = uploaded_file,
                    title             = doc_title,
                    category          = doc_category,
                    progress_callback = progress_callback,
                )
                
                if result["success"]:
                    status_placeholder.empty()
                    progress_placeholder.progress(1.0, text="✅ Ingestion complete!")
                    st.markdown(f"""
                    <div style="background:rgba(16,185,129,.1);border:1px solid rgba(16,185,129,.3);
                                border-radius:8px;padding:0.75rem 1rem;font-size:0.85rem;">
                        ✅ <strong style="color:#34D399;">Success!</strong>
                        <span style="color:#94A3B8;">
                            {result['chunk_count']} chunks from {result['page_count']} pages
                            (Doc ID: {result['doc_id']})
                        </span>
                    </div>
                    """, unsafe_allow_html=True)
                else:
                    st.error(f"❌ {result['message']}")
                
                st.markdown("</div>", unsafe_allow_html=True)
                results_summary.append(result)
            
            successful = sum(1 for r in results_summary if r.get("success"))
            if successful > 0:
                st.balloons()
                st.success(f"🎉 Ingested {successful}/{len(uploaded_files)} documents! Go to Chat to ask questions.")


# ─────────────────────────────────────────────────────────────────────────────
# Existing Documents Table
# ─────────────────────────────────────────────────────────────────────────────
st.markdown("""
<h3 style="color:#F1F5F9;font-weight:700;margin:2rem 0 1rem 0;">
    📚 Knowledge Base Documents
</h3>
""", unsafe_allow_html=True)

if MODULES_OK:
    try:
        documents = get_all_documents()
        
        if not documents:
            st.markdown("""
            <div style="text-align:center;padding:3rem;background:#1A1D2E;
                        border:1px dashed #2D3153;border-radius:12px;color:#4B5563;">
                <div style="font-size:2.5rem;margin-bottom:1rem;">📭</div>
                <div style="font-weight:600;color:#94A3B8;">No documents uploaded yet</div>
                <div style="font-size:0.85rem;margin-top:0.5rem;">
                    Upload PDFs above or click "Load Demo Documents" in the sidebar
                </div>
            </div>
            """, unsafe_allow_html=True)
        else:
            # Summary metrics
            total_chunks = sum(d.get("chunk_count", 0) or 0 for d in documents)
            total_pages  = sum(d.get("page_count", 0)  or 0 for d in documents)
            
            m1, m2, m3 = st.columns(3)
            m1.metric("📄 Total Documents", len(documents))
            m2.metric("📑 Total Pages",     f"{total_pages:,}")
            m3.metric("🧩 Total Chunks",    f"{total_chunks:,}")
            
            st.markdown("<br>", unsafe_allow_html=True)
            
            # Category badge colors
            cat_colors = {
                "510(k) Clearance":          "#818CF8",
                "PMA Approval":              "#F472B6",
                "GMP / Quality Systems":     "#34D399",
                "Clinical Trials":           "#67E8F9",
                "Labeling Requirements":     "#FCD34D",
                "Drug Approval (NDA/ANDA)":  "#FB923C",
                "Biologics (BLA)":           "#A78BFA",
                "Software as Medical Device":"#22D3EE",
                "Post-Market Surveillance":  "#F87171",
            }
            
            for doc in documents:
                cat   = doc.get("category", "General")
                color = cat_colors.get(cat, "#94A3B8")
                date  = doc.get("uploaded_at")
                date_str = date.strftime("%b %d, %Y") if date else "Unknown"
                
                st.markdown(f"""
                <div style="background:#1A1D2E;border:1px solid #2D3153;border-radius:10px;
                            padding:1rem 1.25rem;margin-bottom:0.5rem;
                            display:flex;align-items:center;gap:1rem;flex-wrap:wrap;">
                    <div style="flex:1;min-width:200px;">
                        <div style="font-weight:600;color:#F1F5F9;font-size:0.9rem;">
                            📄 {doc.get('title', doc['filename'])}
                        </div>
                        <div style="color:#64748B;font-size:0.75rem;margin-top:0.2rem;">
                            {doc['filename']}
                        </div>
                    </div>
                    <div style="display:flex;gap:0.5rem;flex-wrap:wrap;align-items:center;">
                        <span style="background:rgba(79,110,247,.1);color:{color};
                                     border:1px solid {color}40;
                                     padding:0.2rem 0.6rem;border-radius:999px;font-size:0.72rem;font-weight:600;">
                            {cat}
                        </span>
                        <span style="color:#94A3B8;font-size:0.78rem;">
                            📑 {doc.get('page_count', '?')} pages
                        </span>
                        <span style="color:#94A3B8;font-size:0.78rem;">
                            🧩 {doc.get('chunk_count', 0) or 0} chunks
                        </span>
                        <span style="color:#94A3B8;font-size:0.78rem;">
                            💾 {doc.get('file_size_kb', 0):,} KB
                        </span>
                        <span style="color:#4B5563;font-size:0.75rem;">
                            {date_str}
                        </span>
                    </div>
                </div>
                """, unsafe_allow_html=True)
    
    except Exception as e:
        st.error(f"⚠️ Could not load documents: {e}")
        st.info("Make sure PostgreSQL is running and the database schema is initialized.")
else:
    st.warning(f"⚠️ Module import error: {IMPORT_ERROR}")
