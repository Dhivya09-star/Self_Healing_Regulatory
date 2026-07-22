"""
pages/01_Chat.py — RAG Chat Interface
======================================

BEGINNER NOTE:
  This is the main chat page where users ask FDA regulatory questions.
  
  FLOW FOR EACH QUERY:
  1. User types question in text input
  2. We retrieve relevant document chunks (retrieval.py)
  3. We generate an answer using the LLM (generation.py)
  4. We display answer + source citations
  5. User can rate the answer 👍 or 👎
  6. If 👎, self-healing kicks in to improve the answer
  
  Streamlit session state:
  - st.session_state stores variables that persist across page reloads
  - We use it to store chat history and the current query result
"""

import streamlit as st
import time
import uuid
from datetime import datetime

# ─────────────────────────────────────────────────────────────────────────────
# Page Config
# ─────────────────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Chat — FDA RAG",
    page_icon="💬",
    layout="wide",
)

# Import the global CSS from app.py by re-applying it
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap');
:root {
    --primary:#4F6EF7; --accent:#06B6D4; --success:#10B981;
    --bg-dark:#0F1117; --bg-card:#1A1D2E; --border:#2D3153;
    --text-primary:#F1F5F9; --text-muted:#94A3B8; --radius:12px;
}
html,body,[class*="css"]{font-family:'Inter',sans-serif!important;color:var(--text-primary)!important;}
.main{background:var(--bg-dark)!important;}
.block-container{padding:2rem 2.5rem!important;max-width:1400px!important;}
.stButton>button{background:linear-gradient(135deg,#4F6EF7,#3B55D4)!important;color:#fff!important;
    border:none!important;border-radius:8px!important;font-weight:600!important;transition:all .2s!important;}
.stButton>button:hover{transform:translateY(-1px)!important;box-shadow:0 8px 25px rgba(79,110,247,.4)!important;}
.stTextInput>div>div>input,.stTextArea>div>div>textarea{
    background:#1A1D2E!important;border:1px solid #2D3153!important;border-radius:8px!important;
    color:#F1F5F9!important;font-family:'Inter',sans-serif!important;}
[data-testid="stMetric"]{background:#1A1D2E!important;border:1px solid #2D3153!important;
    border-radius:12px!important;padding:1rem!important;}
[data-testid="stMetricValue"]{font-size:1.5rem!important;font-weight:800!important;
    background:linear-gradient(135deg,#4F6EF7,#06B6D4)!important;
    -webkit-background-clip:text!important;-webkit-text-fill-color:transparent!important;}
#MainMenu,footer,header{visibility:hidden;}
.stProgress>div>div>div{background:linear-gradient(90deg,#4F6EF7,#06B6D4)!important;border-radius:999px!important;}
</style>
""", unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────────────────────
# Import our core modules
# ─────────────────────────────────────────────────────────────────────────────
try:
    from core.retrieval    import retrieve_relevant_chunks, build_context_string, get_source_citations
    from core.generation   import generate_answer
    from core.self_healing import heal_answer
    from core.database     import log_query, save_feedback
    from core.embeddings   import embed_text
    MODULES_LOADED = True
except ImportError as e:
    MODULES_LOADED = False
    IMPORT_ERROR = str(e)


# ─────────────────────────────────────────────────────────────────────────────
# Session State Initialization
# ─────────────────────────────────────────────────────────────────────────────
if "chat_history"    not in st.session_state: st.session_state.chat_history    = []
if "session_id"      not in st.session_state: st.session_state.session_id      = str(uuid.uuid4())[:8]
if "current_result"  not in st.session_state: st.session_state.current_result  = None
if "feedback_given"  not in st.session_state: st.session_state.feedback_given  = {}


# ─────────────────────────────────────────────────────────────────────────────
# Sidebar
# ─────────────────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("""
    <div style="text-align:center;padding:1rem 0 1.5rem 0;">
        <div style="font-size:2.5rem">💬</div>
        <div style="font-weight:800;font-size:1rem;
                    background:linear-gradient(135deg,#4F6EF7,#06B6D4);
                    -webkit-background-clip:text;-webkit-text-fill-color:transparent;">
            RAG Chat
        </div>
    </div>
    """, unsafe_allow_html=True)
    
    st.markdown("**⚙️ Settings**")
    
    top_k = st.slider(
        "📥 Retrieved Chunks",
        min_value=1, max_value=10, value=5,
        help="How many document chunks to retrieve. More = more context but slower."
    )
    
    threshold = st.slider(
        "🎯 Similarity Threshold",
        min_value=0.0, max_value=1.0, value=0.3, step=0.05,
        help="Minimum similarity score. Higher = stricter matching."
    )
    
    show_sources = st.toggle("📚 Show Source Citations", value=True)
    show_chunks  = st.toggle("🔍 Show Retrieved Chunks", value=False)
    
    st.markdown("---")
    st.markdown(f"**Session:** `{st.session_state.session_id}`")
    st.markdown(f"**Queries this session:** {len(st.session_state.chat_history)}")
    
    if st.button("🗑️ Clear History", use_container_width=True):
        st.session_state.chat_history   = []
        st.session_state.current_result = None
        st.session_state.feedback_given = {}
        st.rerun()
    
    st.markdown("---")
    st.markdown("""
    **💡 Sample Questions:**
    - *How long does 510(k) take?*
    - *What are GMP requirements?*
    - *510k vs PMA difference?*
    - *What is a predicate device?*
    - *Explain De Novo pathway*
    """)


# ─────────────────────────────────────────────────────────────────────────────
# Page Header
# ─────────────────────────────────────────────────────────────────────────────
st.markdown("""
<h1 style="font-size:2rem;font-weight:800;margin-bottom:0.25rem;">
    💬 <span style="background:linear-gradient(135deg,#4F6EF7,#06B6D4);
                    -webkit-background-clip:text;-webkit-text-fill-color:transparent;">
        FDA Regulatory Chat
    </span>
</h1>
<p style="color:#94A3B8;margin-bottom:1.5rem;">
    Ask any question about FDA regulations · Powered by RAG + Self-Healing AI
</p>
""", unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────────────────────
# Query Input
# ─────────────────────────────────────────────────────────────────────────────
with st.form("chat_form", clear_on_submit=True):
    query_col, btn_col = st.columns([5, 1])
    with query_col:
        user_query = st.text_input(
            "Ask a question",
            placeholder="e.g., What is the 510(k) clearance process? How long does FDA approval take?",
            label_visibility="collapsed",
        )
    with btn_col:
        submitted = st.form_submit_button("🔍 Ask", use_container_width=True)


# ─────────────────────────────────────────────────────────────────────────────
# Process Query
# ─────────────────────────────────────────────────────────────────────────────
if submitted and user_query.strip():
    
    if not MODULES_LOADED:
        st.error(f"⚠️ Could not load core modules: {IMPORT_ERROR}")
        st.info("Make sure you've installed all requirements: `pip install -r requirements.txt`")
    else:
        with st.spinner("🔍 Searching documents and generating answer..."):
            start = time.time()
            
            # ── 1. Retrieve relevant chunks ───────────────────────────────
            chunks, category, scores = retrieve_relevant_chunks(
                user_query, top_k=top_k, threshold=threshold
            )
            
            # ── 2. Build context ──────────────────────────────────────────
            context = build_context_string(chunks)
            
            # ── 3. Generate answer ────────────────────────────────────────
            answer, model_used, response_ms = generate_answer(user_query, context)
            
            # ── 4. Get citations ──────────────────────────────────────────
            citations = get_source_citations(chunks)
            
            # ── 5. Log to database ────────────────────────────────────────
            try:
                query_embedding = embed_text(user_query)
                query_id = log_query(
                    query_text       = user_query,
                    query_embedding  = query_embedding,
                    answer_text      = answer,
                    retrieved_chunk_ids = [c["id"] for c in chunks],
                    similarity_scores   = scores,
                    category         = category,
                    response_time_ms = response_ms,
                    model_used       = model_used,
                    session_id       = st.session_state.session_id,
                )
            except Exception as e:
                query_id = None
                st.warning(f"⚠️ Could not save to database: {e}")
            
            # ── 6. Store result in session ────────────────────────────────
            result = {
                "query_id":   query_id,
                "query":      user_query,
                "answer":     answer,
                "chunks":     chunks,
                "citations":  citations,
                "scores":     scores,
                "category":   category,
                "model_used": model_used,
                "elapsed_ms": int((time.time() - start) * 1000),
                "timestamp":  datetime.now().strftime("%H:%M:%S"),
            }
            
            # Add to history
            st.session_state.chat_history.insert(0, result)
            st.session_state.current_result = result


# ─────────────────────────────────────────────────────────────────────────────
# Display Current Result
# ─────────────────────────────────────────────────────────────────────────────
def render_result(result: dict, is_current: bool = False):
    """Render a single query result with answer, citations, and feedback."""
    query_id  = result.get("query_id")
    unique_key = f"q_{query_id}_{result['timestamp'].replace(':','')}"
    
    # ── Query + Metadata ─────────────────────────────────────────────────
    st.markdown(f"""
    <div style="background:#1A1D2E;border:1px solid #2D3153;border-radius:12px;
                padding:1.25rem 1.5rem;margin-bottom:1rem;">
        <div style="display:flex;align-items:center;gap:0.75rem;margin-bottom:0.75rem;flex-wrap:wrap;">
            <span style="font-size:1.5rem;">🧑</span>
            <span style="font-weight:700;color:#F1F5F9;font-size:1rem;">{result['query']}</span>
        </div>
        <div style="display:flex;gap:0.5rem;flex-wrap:wrap;">
            <span style="background:rgba(79,110,247,.15);color:#818CF8;border:1px solid rgba(79,110,247,.3);
                         padding:0.2rem 0.6rem;border-radius:999px;font-size:0.72rem;font-weight:600;">
                📂 {result['category']}
            </span>
            <span style="background:rgba(16,185,129,.15);color:#34D399;border:1px solid rgba(16,185,129,.3);
                         padding:0.2rem 0.6rem;border-radius:999px;font-size:0.72rem;font-weight:600;">
                ⚡ {result['elapsed_ms']}ms
            </span>
            <span style="background:rgba(6,182,212,.15);color:#67E8F9;border:1px solid rgba(6,182,212,.3);
                         padding:0.2rem 0.6rem;border-radius:999px;font-size:0.72rem;font-weight:600;">
                🔍 {len(result['chunks'])} chunks retrieved
            </span>
            <span style="background:rgba(129,140,248,.15);color:#A5B4FC;border:1px solid rgba(129,140,248,.3);
                         padding:0.2rem 0.6rem;border-radius:999px;font-size:0.72rem;font-weight:600;">
                🤖 {result['model_used']}
            </span>
            <span style="color:#4B5563;font-size:0.72rem;padding:0.2rem 0;">
                {result['timestamp']}
            </span>
        </div>
    </div>
    """, unsafe_allow_html=True)
    
    # ── Answer ────────────────────────────────────────────────────────────
    st.markdown(f"""
    <div style="background:linear-gradient(135deg,rgba(79,110,247,.05),rgba(6,182,212,.05));
                border:1px solid rgba(79,110,247,.25);border-radius:12px;
                padding:1.5rem;margin-bottom:1rem;">
        <div style="display:flex;align-items:center;gap:0.5rem;margin-bottom:1rem;">
            <span style="font-size:1.3rem;">⚕️</span>
            <span style="font-weight:700;color:#818CF8;">FDA Regulatory Assistant</span>
        </div>
    """, unsafe_allow_html=True)
    
    st.markdown(result["answer"])
    st.markdown("</div>", unsafe_allow_html=True)
    
    # ── Similarity Scores Bar ─────────────────────────────────────────────
    if result["scores"] and show_sources:
        avg_score = sum(result["scores"]) / len(result["scores"])
        st.markdown(f"""
        <div style="margin-bottom:0.5rem;display:flex;align-items:center;gap:0.75rem;">
            <span style="color:#94A3B8;font-size:0.8rem;white-space:nowrap;">
                📊 Avg. Similarity Score:
            </span>
            <div style="flex:1;background:#0F1117;border-radius:999px;height:8px;overflow:hidden;">
                <div style="width:{avg_score*100:.0f}%;height:100%;
                            background:linear-gradient(90deg,#4F6EF7,#06B6D4);border-radius:999px;">
                </div>
            </div>
            <span style="color:#818CF8;font-weight:700;font-size:0.85rem;white-space:nowrap;">
                {avg_score:.1%}
            </span>
        </div>
        """, unsafe_allow_html=True)
    
    # ── Source Citations ──────────────────────────────────────────────────
    if show_sources and result["citations"]:
        with st.expander(f"📚 Source Citations ({len(result['citations'])} documents)", expanded=is_current):
            for i, cite in enumerate(result["citations"]):
                sim_color = "#34D399" if cite["similarity"] > 0.7 else "#FCD34D" if cite["similarity"] > 0.4 else "#FCA5A5"
                st.markdown(f"""
                <div style="background:#0F1117;border:1px solid #1E2235;border-radius:8px;
                            padding:0.75rem 1rem;margin-bottom:0.5rem;">
                    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:0.4rem;">
                        <span style="font-weight:600;color:#CBD5E1;font-size:0.85rem;">
                            📄 {cite['title']}
                        </span>
                        <span style="color:{sim_color};font-weight:700;font-size:0.8rem;">
                            {cite['similarity']:.1%} match
                        </span>
                    </div>
                    <div style="color:#64748B;font-size:0.75rem;margin-bottom:0.25rem;">
                        Page {cite['page']} · {cite['category']}
                    </div>
                    <div style="color:#94A3B8;font-size:0.8rem;font-style:italic;
                                border-left:2px solid #2D3153;padding-left:0.75rem;">
                        "{cite['excerpt']}"
                    </div>
                </div>
                """, unsafe_allow_html=True)
    
    # ── Retrieved Chunks (debug view) ─────────────────────────────────────
    if show_chunks and result["chunks"]:
        with st.expander(f"🔍 Raw Retrieved Chunks ({len(result['chunks'])})", expanded=False):
            for i, chunk in enumerate(result["chunks"]):
                st.markdown(f"""
                <div style="background:#0A0D14;border:1px solid #1A1D2E;border-radius:8px;
                            padding:0.75rem;margin-bottom:0.4rem;font-size:0.8rem;font-family:monospace;">
                    <div style="color:#818CF8;margin-bottom:0.25rem;">
                        Chunk #{i+1} | Doc: {chunk.get('doc_title','?')} | 
                        Page: {chunk.get('page_number','?')} | 
                        Similarity: {chunk.get('similarity',0):.3f}
                    </div>
                    <div style="color:#94A3B8;">{chunk['content'][:300]}...</div>
                </div>
                """, unsafe_allow_html=True)
    
    # ── Feedback Buttons ──────────────────────────────────────────────────
    if query_id and query_id not in st.session_state.feedback_given:
        st.markdown("**Was this answer helpful?**")
        fb_col1, fb_col2, fb_col3 = st.columns([1, 1, 8])
        
        with fb_col1:
            if st.button("👍 Yes", key=f"up_{unique_key}"):
                try:
                    save_feedback(query_id=query_id, rating=1)
                    st.session_state.feedback_given[query_id] = "positive"
                    st.success("✅ Thanks for the feedback!")
                    time.sleep(0.5)
                    st.rerun()
                except Exception as e:
                    st.error(f"Could not save feedback: {e}")
        
        with fb_col2:
            if st.button("👎 No", key=f"down_{unique_key}"):
                st.session_state.feedback_given[query_id] = "negative_pending"
                st.rerun()
    
    # ── Feedback given indicators ─────────────────────────────────────────
    elif query_id in st.session_state.feedback_given:
        feedback_status = st.session_state.feedback_given[query_id]
        
        if feedback_status == "positive":
            st.markdown("""
            <div style="background:rgba(16,185,129,.1);border:1px solid rgba(16,185,129,.3);
                        border-radius:8px;padding:0.5rem 1rem;display:inline-block;font-size:0.85rem;">
                ✅ <span style="color:#34D399;">Marked as helpful — thank you!</span>
            </div>
            """, unsafe_allow_html=True)
        
        elif feedback_status == "negative_pending" and is_current:
            # ── Self-Healing Trigger ──────────────────────────────────────
            st.markdown("""
            <div style="background:rgba(239,68,68,.1);border:1px solid rgba(239,68,68,.3);
                        border-radius:8px;padding:0.75rem 1rem;margin-bottom:0.75rem;">
                <span style="color:#FCA5A5;font-weight:600;">
                    👎 Marked as not helpful
                </span>
                <span style="color:#94A3B8;"> — Click below to activate self-healing!</span>
            </div>
            """, unsafe_allow_html=True)
            
            try:
                save_feedback(query_id=query_id, rating=-1)
            except Exception:
                pass
            
            if st.button("🔧 Improve This Answer (Self-Healing)", 
                        key=f"heal_{unique_key}", use_container_width=False):
                
                with st.spinner("🔧 Self-healing in progress — diagnosing and improving the answer..."):
                    heal_result = heal_answer(
                        query_id       = query_id,
                        query          = result["query"],
                        original_answer = result["answer"],
                        original_chunks = result["chunks"],
                        similarity_scores = result["scores"],
                    )
                
                if heal_result["success"]:
                    st.session_state.feedback_given[query_id] = "healed"
                    
                    st.markdown("""
                    <div style="background:linear-gradient(135deg,rgba(16,185,129,.1),rgba(6,182,212,.1));
                                border:1px solid rgba(16,185,129,.3);border-radius:12px;
                                padding:1.25rem 1.5rem;margin-top:0.75rem;">
                        <div style="font-size:1.1rem;font-weight:700;color:#34D399;margin-bottom:0.75rem;">
                            ✨ Self-Healing Complete!
                        </div>
                    """, unsafe_allow_html=True)
                    
                    st.markdown(f"""
                    **Diagnosis:** {heal_result['diagnosis']['explanation']}
                    
                    **Strategy applied:** Retrieved {heal_result['chunks_used']} chunks with expanded queries
                    """)
                    
                    st.markdown("**🔄 Improved Answer:**")
                    st.markdown(heal_result["improved_answer"])
                    
                    if heal_result.get("citations"):
                        with st.expander("📚 Improved Answer Sources"):
                            for cite in heal_result["citations"][:3]:
                                st.markdown(f"• **{cite['title']}** (Page {cite['page']}, {cite['similarity']:.1%} match)")
                    
                    st.markdown("</div>", unsafe_allow_html=True)
                else:
                    st.error("Self-healing could not generate a better answer. Please upload more relevant documents.")
        
        elif feedback_status == "healed":
            st.markdown("""
            <div style="background:rgba(16,185,129,.1);border:1px solid rgba(16,185,129,.3);
                        border-radius:8px;padding:0.5rem 1rem;display:inline-block;">
                ✨ <span style="color:#34D399;">Self-healing was applied to this answer</span>
            </div>
            """, unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────────────────────
# Display Chat History
# ─────────────────────────────────────────────────────────────────────────────
if not st.session_state.chat_history:
    st.markdown("""
    <div style="text-align:center;padding:4rem 0;color:#4B5563;">
        <div style="font-size:3rem;margin-bottom:1rem;">💬</div>
        <div style="font-size:1rem;font-weight:600;color:#94A3B8;">
            Ask your first FDA regulatory question above!
        </div>
        <div style="font-size:0.85rem;margin-top:0.5rem;">
            Try: "What is the 510(k) clearance process?"
        </div>
    </div>
    """, unsafe_allow_html=True)
else:
    for i, result in enumerate(st.session_state.chat_history):
        render_result(result, is_current=(i == 0))
        if i < len(st.session_state.chat_history) - 1:
            st.markdown("<hr style='border-color:#1E2235;margin:1.5rem 0;'>", unsafe_allow_html=True)
