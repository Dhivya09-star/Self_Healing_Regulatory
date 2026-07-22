"""
pages/03_Dashboard.py — Analytics Dashboard
=============================================

BEGINNER NOTE:
  This is the "brain" of the system's analytics.
  It shows real-time metrics about:
  - How many queries were asked
  - How accurate the system is (based on 👍/👎 feedback)
  - Which FDA categories are most queried
  - How the self-healing system has improved answers
  - Query volume trends over time
  
  We use Plotly for interactive charts — users can hover, zoom, and explore!
  
  COLOR THEME: Dark mode with purple/blue gradient (feels very premium)
"""

import streamlit as st
import plotly.express       as px
import plotly.graph_objects as go
from   plotly.subplots      import make_subplots
import pandas as pd
from   datetime             import datetime, timedelta
import random

st.set_page_config(
    page_title="Dashboard — FDA RAG",
    page_icon="📊",
    layout="wide",
)

# ─────────────────────────────────────────────────────────────────────────────
# Global CSS
# ─────────────────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap');
:root {
    --primary:#4F6EF7; --accent:#06B6D4; --success:#10B981; --warning:#F59E0B;
    --danger:#EF4444; --purple:#8B5CF6; --pink:#EC4899;
    --bg-dark:#0F1117; --bg-card:#1A1D2E; --bg-hover:#232640;
    --border:#2D3153; --text-primary:#F1F5F9; --text-muted:#94A3B8; --radius:12px;
}
html,body,[class*="css"]{font-family:'Inter',sans-serif!important;color:var(--text-primary)!important;}
.main{background:var(--bg-dark)!important;}
.block-container{padding:1.5rem 2.5rem!important;max-width:1600px!important;}
[data-testid="stMetric"]{
    background:var(--bg-card)!important;border:1px solid var(--border)!important;
    border-radius:var(--radius)!important;padding:1.25rem!important;
    transition:all .25s ease!important;
}
[data-testid="stMetric"]:hover{
    border-color:var(--primary)!important;transform:translateY(-2px)!important;
    box-shadow:0 0 30px rgba(79,110,247,.15)!important;
}
[data-testid="stMetricValue"]{font-size:2rem!important;font-weight:800!important;
    background:linear-gradient(135deg,#4F6EF7,#06B6D4)!important;
    -webkit-background-clip:text!important;-webkit-text-fill-color:transparent!important;}
[data-testid="stMetricLabel"]{color:var(--text-muted)!important;font-size:0.75rem!important;
    font-weight:600!important;text-transform:uppercase!important;letter-spacing:.05em!important;}
[data-testid="stMetricDelta"]{font-size:0.8rem!important;}
.stButton>button{background:linear-gradient(135deg,#4F6EF7,#3B55D4)!important;
    color:#fff!important;border:none!important;border-radius:8px!important;font-weight:600!important;}
#MainMenu,footer,header{visibility:hidden;}
</style>
""", unsafe_allow_html=True)

# ─────────────────────────────────────────────────────────────────────────────
# Plotly Theme — all charts use this for consistent dark styling
# ─────────────────────────────────────────────────────────────────────────────
PLOTLY_THEME = dict(
    paper_bgcolor = "#0F1117",
    plot_bgcolor  = "#0F1117",
    font          = dict(family="Inter", color="#94A3B8", size=12),
    colorway      = ["#4F6EF7", "#06B6D4", "#10B981", "#F59E0B", "#EC4899", "#8B5CF6", "#F87171"],
    xaxis         = dict(gridcolor="#1E2235", linecolor="#2D3153", tickcolor="#2D3153"),
    yaxis         = dict(gridcolor="#1E2235", linecolor="#2D3153", tickcolor="#2D3153"),
    margin        = dict(l=20, r=20, t=40, b=20),
)

def apply_theme(fig):
    """Apply the dark theme to any Plotly figure."""
    fig.update_layout(**PLOTLY_THEME)
    return fig


# ─────────────────────────────────────────────────────────────────────────────
# Data Loading (with fallback demo data if DB not available)
# ─────────────────────────────────────────────────────────────────────────────
@st.cache_data(ttl=30)  # Cache for 30 seconds to avoid hammering the DB
def load_dashboard_data():
    """Load all analytics data. Returns dict of DataFrames."""
    try:
        from core.database import (
            get_analytics_summary, get_queries_over_time,
            get_category_distribution, get_recent_queries,
            get_healing_effectiveness, get_feedback_trend,
        )
        
        summary        = get_analytics_summary()
        queries_time   = get_queries_over_time(days=14)
        categories     = get_category_distribution()
        recent_queries = get_recent_queries(limit=15)
        healing_data   = get_healing_effectiveness()
        feedback_trend = get_feedback_trend(days=14)
        
        return {
            "summary":        summary,
            "queries_time":   queries_time,
            "categories":     categories,
            "recent_queries": recent_queries,
            "healing_data":   healing_data,
            "feedback_trend": feedback_trend,
            "is_real":        True,
        }
    
    except Exception as e:
        # Return realistic demo data so the dashboard looks good even without DB
        return _generate_demo_data()


def _generate_demo_data():
    """Generate realistic demo data for presentation when DB is unavailable."""
    from datetime import date, timedelta
    import math
    
    today = date.today()
    dates = [(today - timedelta(days=13-i)) for i in range(14)]
    
    # Simulated query volume with realistic variance and growth trend
    base_queries = [3, 5, 4, 8, 12, 10, 7, 15, 18, 14, 20, 22, 19, 25]
    queries_time = [
        {"date": d, "query_count": q, "avg_response_ms": 1200 + random.randint(-200, 400)}
        for d, q in zip(dates, base_queries)
    ]
    
    categories = [
        {"category": "510(k) Clearance",          "query_count": 42, "positive": 36, "negative": 6},
        {"category": "GMP / Quality Systems",      "query_count": 38, "positive": 32, "negative": 6},
        {"category": "PMA Approval",               "query_count": 28, "positive": 22, "negative": 6},
        {"category": "Clinical Trials",            "query_count": 24, "positive": 20, "negative": 4},
        {"category": "Drug Approval (NDA/ANDA)",   "query_count": 20, "positive": 17, "negative": 3},
        {"category": "Software as Medical Device", "query_count": 18, "positive": 15, "negative": 3},
        {"category": "Post-Market Surveillance",   "query_count": 14, "positive": 12, "negative": 2},
        {"category": "Labeling Requirements",      "query_count": 12, "positive": 10, "negative": 2},
        {"category": "Biologics (BLA)",            "query_count": 10, "positive": 8,  "negative": 2},
        {"category": "General Regulatory",         "query_count": 8,  "positive": 7,  "negative": 1},
    ]
    
    recent_queries = [
        {"id": i+1, "query_text": q, "category": c, "response_time_ms": r,
         "created_at": datetime.now() - timedelta(hours=i*2), "rating": rt, "was_improved": wi}
        for i, (q, c, r, rt, wi) in enumerate([
            ("How long does 510k clearance take?",        "510(k) Clearance",  1234, 1,    False),
            ("What are GMP requirements?",                "GMP / Quality",     987,  1,    False),
            ("Difference between 510k and PMA?",          "510(k) Clearance",  1678, -1,   True ),
            ("What is a predicate device?",               "510(k) Clearance",  892,  1,    False),
            ("Clinical trial requirements for devices",   "Clinical Trials",   1567, 1,    False),
            ("PMA clinical data requirements",            "PMA Approval",      1456, 1,    False),
            ("What is CAPA in GMP?",                      "GMP / Quality",     1123, -1,   True ),
            ("NDA vs ANDA difference",                    "Drug Approval",     1345, 1,    False),
            ("SaMD risk classification",                  "Software as MD",    1678, 1,    False),
            ("Post-market MDR requirements",              "Post-Market",       1234, 1,    False),
        ])
    ]
    
    healing_data = [
        {"date": today - timedelta(days=i*2), "healed_count": h, "avg_improvement": imp}
        for i, (h, imp) in enumerate([(1, 0.78), (2, 0.82), (1, 0.75), (3, 0.88), (2, 0.91), (1, 0.85)])
    ]
    
    feedback_trend = [
        {"date": d, "positive": max(0, q - random.randint(0, 2)), "negative": random.randint(0, 2)}
        for d, q in zip(dates, base_queries)
    ]
    
    return {
        "summary": {
            "total_documents": 8, "total_chunks": 967, "total_queries": 214,
            "positive_feedback": 178, "negative_feedback": 28, "total_healed": 22,
            "accuracy_score": 86.4, "calculated_at": datetime.now(),
        },
        "queries_time":   queries_time,
        "categories":     categories,
        "recent_queries": recent_queries,
        "healing_data":   healing_data,
        "feedback_trend": feedback_trend,
        "is_real":        False,
    }


# ─────────────────────────────────────────────────────────────────────────────
# Sidebar
# ─────────────────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("""
    <div style="text-align:center;padding:1rem 0 1.5rem 0;">
        <div style="font-size:2.5rem">📊</div>
        <div style="font-weight:800;font-size:1rem;
                    background:linear-gradient(135deg,#4F6EF7,#06B6D4);
                    -webkit-background-clip:text;-webkit-text-fill-color:transparent;">
            Analytics Dashboard
        </div>
    </div>
    """, unsafe_allow_html=True)
    
    st.markdown("**⚙️ Dashboard Settings**")
    time_range = st.selectbox("Time Range", ["Last 7 Days", "Last 14 Days", "Last 30 Days"], index=1)
    
    auto_refresh = st.toggle("🔄 Auto-Refresh (30s)", value=False)
    
    st.markdown("---")
    
    if st.button("🔄 Refresh Data", use_container_width=True):
        st.cache_data.clear()
        st.rerun()
    
    st.markdown("""
    ---
    **📘 How to read this dashboard:**
    
    - **Accuracy Score**: % of answers rated 👍
    - **Self-Healing Rate**: % of bad answers that were improved
    - **Similarity Score**: How well retrieved chunks matched the query
    - **Response Time**: End-to-end query processing time
    """)


# Auto-refresh
if auto_refresh:
    import time
    time.sleep(30)
    st.cache_data.clear()
    st.rerun()


# ─────────────────────────────────────────────────────────────────────────────
# Load Data
# ─────────────────────────────────────────────────────────────────────────────
data = load_dashboard_data()
summary = data["summary"]

if not data.get("is_real"):
    st.info("ℹ️ Showing demo data — connect to PostgreSQL and seed data to see real analytics.")


# ─────────────────────────────────────────────────────────────────────────────
# Page Header
# ─────────────────────────────────────────────────────────────────────────────
st.markdown("""
<h1 style="font-size:2rem;font-weight:800;margin-bottom:0.25rem;">
    📊 <span style="background:linear-gradient(135deg,#4F6EF7,#06B6D4);
                    -webkit-background-clip:text;-webkit-text-fill-color:transparent;">
        Analytics Dashboard
    </span>
</h1>
<p style="color:#94A3B8;margin-bottom:0;">
    Real-time system performance · Self-healing effectiveness · Query intelligence
</p>
""", unsafe_allow_html=True)

# Last updated
calc_at = summary.get("calculated_at", datetime.now())
if isinstance(calc_at, datetime):
    st.markdown(f"""
    <div style="color:#4B5563;font-size:0.75rem;margin-bottom:1.5rem;">
        🕐 Last updated: {calc_at.strftime('%H:%M:%S')} · Auto-refresh: {'ON' if auto_refresh else 'OFF'}
    </div>
    """, unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────────────────────
# ROW 1: Key Metrics
# ─────────────────────────────────────────────────────────────────────────────
st.markdown("### 📈 Key Performance Metrics")

m1, m2, m3, m4, m5, m6 = st.columns(6)

total_queries    = summary.get("total_queries",    0) or 0
pos_feedback     = summary.get("positive_feedback", 0) or 0
neg_feedback     = summary.get("negative_feedback", 0) or 0
total_healed     = summary.get("total_healed",     0) or 0
accuracy_score   = float(summary.get("accuracy_score", 0) or 0)
total_docs       = summary.get("total_documents",  0) or 0
total_chunks     = summary.get("total_chunks",     0) or 0
total_feedback   = pos_feedback + neg_feedback
healing_rate     = round(100 * total_healed / max(neg_feedback, 1), 1)

with m1:
    st.metric("📄 Documents",  total_docs,   delta=f"+{total_docs} ingested")
with m2:
    st.metric("🧩 Chunks",     f"{total_chunks:,}", delta="Vector indexed")
with m3:
    st.metric("💬 Total Queries", f"{total_queries:,}", delta=f"+{max(total_queries//14,1)}/day avg")
with m4:
    st.metric("🎯 Accuracy Score", f"{accuracy_score:.1f}%",
              delta=f"{'↑' if accuracy_score > 80 else '↓'} target: 85%",
              delta_color="normal" if accuracy_score > 80 else "inverse")
with m5:
    st.metric("🔧 Answers Healed", total_healed, delta=f"{healing_rate:.0f}% heal rate")
with m6:
    satisfaction = round(accuracy_score / 20, 1)  # Convert % to 5-star scale
    st.metric("⭐ User Satisfaction", f"{satisfaction:.1f}/5.0", delta="Based on feedback")

st.markdown("<br>", unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────────────────────
# ROW 2: Accuracy Gauge + Query Volume Time Series
# ─────────────────────────────────────────────────────────────────────────────
gauge_col, trend_col = st.columns([1, 2])

with gauge_col:
    st.markdown("#### 🎯 System Accuracy")
    
    # Accuracy Gauge Chart
    fig_gauge = go.Figure(go.Indicator(
        mode  = "gauge+number+delta",
        value = accuracy_score,
        delta = {"reference": 80, "increasing": {"color": "#10B981"}, "decreasing": {"color": "#EF4444"}},
        title = {"text": "Accuracy Score (%)", "font": {"size": 14, "color": "#94A3B8"}},
        number= {"suffix": "%", "font": {"size": 42, "color": "#F1F5F9"}},
        gauge = {
            "axis": {
                "range": [0, 100],
                "tickcolor": "#2D3153",
                "tickfont": {"color": "#94A3B8"},
            },
            "bar": {"color": "#4F6EF7", "thickness": 0.3},
            "bgcolor": "#1A1D2E",
            "bordercolor": "#2D3153",
            "steps": [
                {"range": [0,  50],  "color": "rgba(239,68,68,.15)"},
                {"range": [50, 75],  "color": "rgba(245,158,11,.15)"},
                {"range": [75, 100], "color": "rgba(16,185,129,.15)"},
            ],
            "threshold": {
                "line":  {"color": "#10B981", "width": 3},
                "thickness": 0.8,
                "value": 85,
            },
        },
    ))
    fig_gauge.update_layout(height=280, **PLOTLY_THEME)
    st.plotly_chart(fig_gauge, use_container_width=True)
    
    # Feedback breakdown below gauge
    if total_feedback > 0:
        st.markdown(f"""
        <div style="display:flex;gap:0.5rem;margin-top:-0.5rem;">
            <div style="flex:1;background:rgba(16,185,129,.1);border:1px solid rgba(16,185,129,.3);
                        border-radius:8px;padding:0.75rem;text-align:center;">
                <div style="font-size:1.4rem;font-weight:800;color:#34D399;">{pos_feedback}</div>
                <div style="font-size:0.7rem;color:#94A3B8;">👍 Helpful</div>
            </div>
            <div style="flex:1;background:rgba(239,68,68,.1);border:1px solid rgba(239,68,68,.3);
                        border-radius:8px;padding:0.75rem;text-align:center;">
                <div style="font-size:1.4rem;font-weight:800;color:#FCA5A5;">{neg_feedback}</div>
                <div style="font-size:0.7rem;color:#94A3B8;">👎 Not Helpful</div>
            </div>
            <div style="flex:1;background:rgba(79,110,247,.1);border:1px solid rgba(79,110,247,.3);
                        border-radius:8px;padding:0.75rem;text-align:center;">
                <div style="font-size:1.4rem;font-weight:800;color:#818CF8;">{total_healed}</div>
                <div style="font-size:0.7rem;color:#94A3B8;">🔧 Healed</div>
            </div>
        </div>
        """, unsafe_allow_html=True)


with trend_col:
    st.markdown("#### 📈 Query Volume & Response Time (Last 14 Days)")
    
    qt_data = data["queries_time"]
    if qt_data:
        df_time = pd.DataFrame(qt_data)
        df_time["date"] = pd.to_datetime(df_time["date"])
        df_time = df_time.sort_values("date")
        
        # Dual-axis chart: query volume (bars) + response time (line)
        fig_trend = make_subplots(specs=[[{"secondary_y": True}]])
        
        fig_trend.add_trace(
            go.Bar(
                x=df_time["date"],
                y=df_time["query_count"],
                name="Queries",
                marker_color="rgba(79,110,247,0.7)",
                marker_line_color="#4F6EF7",
                marker_line_width=1,
                hovertemplate="<b>%{x|%b %d}</b><br>Queries: %{y}<extra></extra>",
            ),
            secondary_y=False,
        )
        
        fig_trend.add_trace(
            go.Scatter(
                x=df_time["date"],
                y=df_time["avg_response_ms"],
                name="Avg Response (ms)",
                line=dict(color="#06B6D4", width=2.5),
                mode="lines+markers",
                marker=dict(size=6, color="#06B6D4"),
                hovertemplate="<b>%{x|%b %d}</b><br>Avg response: %{y:.0f}ms<extra></extra>",
            ),
            secondary_y=True,
        )
        
        fig_trend.update_layout(
            height=280, 
            legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0),
            hovermode="x unified",
            **PLOTLY_THEME,
        )
        fig_trend.update_yaxes(title_text="Query Count",    secondary_y=False,  gridcolor="#1E2235")
        fig_trend.update_yaxes(title_text="Response (ms)", secondary_y=True,   gridcolor="rgba(0,0,0,0)")
        fig_trend.update_xaxes(tickformat="%b %d",         gridcolor="#1E2235")
        
        st.plotly_chart(fig_trend, use_container_width=True)
    else:
        st.info("No time-series data yet. Ask some questions first!")


st.markdown("<br>", unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────────────────────
# ROW 3: Category Donut + Feedback Trend + Self-Healing Bar
# ─────────────────────────────────────────────────────────────────────────────
cat_col, fb_col, heal_col = st.columns(3)

with cat_col:
    st.markdown("#### 🗂️ Query Distribution by Category")
    
    cats = data["categories"]
    if cats:
        df_cat = pd.DataFrame(cats)
        
        fig_donut = go.Figure(go.Pie(
            labels    = df_cat["category"],
            values    = df_cat["query_count"],
            hole      = 0.55,
            textinfo  = "percent",
            textfont  = dict(size=11, color="#F1F5F9"),
            hovertemplate = "<b>%{label}</b><br>Queries: %{value}<br>Share: %{percent}<extra></extra>",
            marker    = dict(
                colors=["#4F6EF7","#06B6D4","#10B981","#F59E0B","#EC4899",
                        "#8B5CF6","#F87171","#34D399","#67E8F9","#FCD34D"],
                line=dict(color="#0F1117", width=2)
            ),
        ))
        
        fig_donut.update_layout(
            height=300,
            legend=dict(
                orientation="v", font=dict(size=9, color="#94A3B8"),
                x=1.02, y=0.5,
            ),
            annotations=[dict(
                text=f"<b>{sum(c['query_count'] for c in cats)}</b><br><span style='font-size:10px'>Total</span>",
                x=0.5, y=0.5, font_size=14, showarrow=False,
                font=dict(color="#F1F5F9"),
            )],
            **PLOTLY_THEME,
        )
        fig_donut.update_layout(paper_bgcolor="#0F1117", plot_bgcolor="#0F1117")
        
        st.plotly_chart(fig_donut, use_container_width=True)
    else:
        st.info("No category data yet.")


with fb_col:
    st.markdown("#### 📊 Daily Feedback Trend")
    
    fb_data = data["feedback_trend"]
    if fb_data:
        df_fb = pd.DataFrame(fb_data)
        df_fb["date"] = pd.to_datetime(df_fb["date"])
        df_fb = df_fb.sort_values("date")
        
        fig_fb = go.Figure()
        
        fig_fb.add_trace(go.Scatter(
            x=df_fb["date"],
            y=df_fb["positive"],
            name="👍 Positive",
            fill="tonexty" if len(df_fb) > 1 else "tozeroy",
            fillcolor="rgba(16,185,129,0.15)",
            line=dict(color="#10B981", width=2),
            mode="lines+markers",
            marker=dict(size=5),
            hovertemplate="%{x|%b %d}: %{y} positive<extra></extra>",
        ))
        
        fig_fb.add_trace(go.Scatter(
            x=df_fb["date"],
            y=df_fb["negative"],
            name="👎 Negative",
            fill="tozeroy",
            fillcolor="rgba(239,68,68,0.1)",
            line=dict(color="#EF4444", width=2),
            mode="lines+markers",
            marker=dict(size=5),
            hovertemplate="%{x|%b %d}: %{y} negative<extra></extra>",
        ))
        
        fig_fb.update_layout(
            height=300,
            legend=dict(orientation="h", yanchor="bottom", y=1.02),
            hovermode="x unified",
            **PLOTLY_THEME,
        )
        fig_fb.update_xaxes(tickformat="%b %d")
        
        st.plotly_chart(fig_fb, use_container_width=True)
    else:
        st.info("No feedback data yet. Rate some answers!")


with heal_col:
    st.markdown("#### 🔧 Self-Healing Effectiveness")
    
    heal_data = data["healing_data"]
    if heal_data:
        df_heal = pd.DataFrame(heal_data)
        df_heal["date"] = pd.to_datetime(df_heal["date"])
        df_heal = df_heal.sort_values("date")
        
        fig_heal = make_subplots(specs=[[{"secondary_y": True}]])
        
        fig_heal.add_trace(
            go.Bar(
                x=df_heal["date"],
                y=df_heal["healed_count"],
                name="Healed",
                marker_color="rgba(139,92,246,0.7)",
                marker_line_color="#8B5CF6",
                marker_line_width=1,
                hovertemplate="<b>%{x|%b %d}</b><br>Healed: %{y}<extra></extra>",
            ),
            secondary_y=False,
        )
        
        if "avg_improvement" in df_heal.columns:
            fig_heal.add_trace(
                go.Scatter(
                    x=df_heal["date"],
                    y=df_heal["avg_improvement"] * 100,
                    name="Improvement %",
                    line=dict(color="#EC4899", width=2.5),
                    mode="lines+markers",
                    marker=dict(size=6),
                    hovertemplate="<b>%{x|%b %d}</b><br>Improvement: %{y:.1f}%<extra></extra>",
                ),
                secondary_y=True,
            )
        
        fig_heal.update_layout(
            height=300,
            legend=dict(orientation="h", yanchor="bottom", y=1.02),
            **PLOTLY_THEME,
        )
        fig_heal.update_xaxes(tickformat="%b %d")
        fig_heal.update_yaxes(title_text="Healed Count", secondary_y=False)
        fig_heal.update_yaxes(title_text="Quality %",    secondary_y=True, gridcolor="rgba(0,0,0,0)")
        
        st.plotly_chart(fig_heal, use_container_width=True)
        
        # Healing KPIs below chart
        total_h = sum(h["healed_count"] for h in heal_data)
        avg_imp = sum(h.get("avg_improvement", 0) for h in heal_data) / max(len(heal_data), 1)
        
        col_a, col_b = st.columns(2)
        col_a.markdown(f"""
        <div style="background:rgba(139,92,246,.1);border:1px solid rgba(139,92,246,.3);
                    border-radius:8px;padding:0.6rem;text-align:center;">
            <div style="font-size:1.3rem;font-weight:800;color:#A78BFA;">{total_h}</div>
            <div style="font-size:0.7rem;color:#94A3B8;">Answers Healed</div>
        </div>
        """, unsafe_allow_html=True)
        col_b.markdown(f"""
        <div style="background:rgba(236,72,153,.1);border:1px solid rgba(236,72,153,.3);
                    border-radius:8px;padding:0.6rem;text-align:center;">
            <div style="font-size:1.3rem;font-weight:800;color:#F472B6;">{avg_imp:.0%}</div>
            <div style="font-size:0.7rem;color:#94A3B8;">Avg Quality Gain</div>
        </div>
        """, unsafe_allow_html=True)
    
    else:
        st.info("No self-healing events yet. Rate some answers poorly to trigger it!")


st.markdown("<br>", unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────────────────────
# ROW 4: Category Accuracy Heatmap
# ─────────────────────────────────────────────────────────────────────────────
st.markdown("#### 🌡️ Category Accuracy Heatmap")

cats = data["categories"]
if cats:
    df_cat = pd.DataFrame(cats)
    
    # Compute accuracy per category
    df_cat["total_feedback"] = df_cat["positive"] + df_cat["negative"]
    df_cat["accuracy"] = (
        df_cat["positive"] / df_cat["total_feedback"].clip(lower=1) * 100
    ).round(1)
    
    # Create horizontal bar chart styled as heatmap
    df_cat_sorted = df_cat.sort_values("accuracy", ascending=True)
    
    fig_heatmap = go.Figure(go.Bar(
        x=df_cat_sorted["accuracy"],
        y=df_cat_sorted["category"],
        orientation="h",
        marker=dict(
            color=df_cat_sorted["accuracy"],
            colorscale=[[0, "#EF4444"], [0.5, "#F59E0B"], [1, "#10B981"]],
            cmin=0, cmax=100,
            showscale=True,
            colorbar=dict(
                title=dict(text="%", side="right"),
                tickcolor="#94A3B8",
                tickfont=dict(color="#94A3B8"),
                len=0.9,
            ),
        ),
        text=[f"{v:.1f}%" for v in df_cat_sorted["accuracy"]],
        textposition="outside",
        textfont=dict(color="#F1F5F9", size=11),
        hovertemplate=(
            "<b>%{y}</b><br>"
            "Accuracy: %{x:.1f}%<br>"
            "<extra></extra>"
        ),
    ))
    
    fig_heatmap.update_layout(height=380, xaxis_range=[0, 110], **PLOTLY_THEME)
    fig_heatmap.update_xaxes(title_text="Accuracy (%)", ticksuffix="%")
    fig_heatmap.update_yaxes(tickfont=dict(size=11))
    
    st.plotly_chart(fig_heatmap, use_container_width=True)

st.markdown("<br>", unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────────────────────
# Footer
# ─────────────────────────────────────────────────────────────────────────────
st.markdown("<br><br>", unsafe_allow_html=True)
st.markdown("""
<div style="text-align:center;padding:2rem;border-top:1px solid #1E2235;color:#4B5563;font-size:0.8rem;">
    FDA RAG Intelligence System v1.0 · Built with Streamlit + PostgreSQL + pgvector + sentence-transformers
    <br>
    <span style="color:#2D3153;">
        Self-healing AI for FDA regulatory intelligence · Portfolio Project
    </span>
</div>
""", unsafe_allow_html=True)
