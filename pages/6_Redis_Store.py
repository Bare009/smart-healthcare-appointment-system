"""
Redis Data Viewer
Browse all Gemini AI responses stored in Redis (NoSQL)
Demonstrates: Redis Lists, Hashes, Key-Value storage, NoSQL + SQL hybrid architecture
"""

import streamlit as st
import pandas as pd
import json
from datetime import datetime
from database.connection import initialize_pool
from services.gemini_service import (
    get_all_gemini_responses, get_gemini_response_count,
    get_redis_status, REDIS_AVAILABLE
)

# Page config
st.set_page_config(page_title="Redis Store", page_icon="🗄️", layout="wide")

@st.cache_resource
def init_database():
    initialize_pool()
    return True

init_database()

# ── CSS ──
st.markdown("""
<style>
.redis-header {
    font-size: 2.4rem; font-weight: 800;
    background: linear-gradient(135deg, #D32F2F, #F44336, #FF8A80);
    -webkit-background-clip: text; -webkit-text-fill-color: transparent;
    text-align: center; padding: 1rem 0 0.6rem;
}
.header-line {
    height: 4px;
    background: linear-gradient(90deg, transparent, #F44336, #FF8A80, #F44336, transparent);
    border: none; border-radius: 2px; margin-bottom: 1.5rem;
}
.status-row { display:flex; gap:1rem; margin-bottom:1.5rem; flex-wrap:wrap; }
.status-box { flex:1; min-width:130px; padding:1.1rem 0.8rem; border-radius:12px;
              text-align:center; color:#fff; box-shadow:0 3px 10px rgba(0,0,0,0.13); }
.status-box .s-num  { font-size:1.8rem; font-weight:800; }
.status-box .s-label { font-size:0.82rem; opacity:0.9; }
.s-connected { background:linear-gradient(135deg,#2E7D32,#66BB6A); }
.s-disconnected { background:linear-gradient(135deg,#C62828,#EF5350); }
.s-version { background:linear-gradient(135deg,#1565C0,#42A5F5); }
.s-memory  { background:linear-gradient(135deg,#4A148C,#AB47BC); }
.s-keys    { background:linear-gradient(135deg,#E65100,#FFA726); }
.s-responses { background:linear-gradient(135deg,#00695C,#4DB6AC); }
.response-card {
    border: 1px solid #ddd; border-radius: 12px; padding: 1.2rem;
    margin: 0.6rem 0; background: #fff;
}
.rc-gemini  { border-left: 6px solid #4CAF50; }
.rc-fallback { border-left: 6px solid #FF9800; }
.urgency-badge {
    display: inline-block; padding: 0.2rem 0.8rem; border-radius: 20px;
    font-weight: 700; font-size: 0.9rem; color: #fff;
}
.ub-high   { background: #F44336; }
.ub-medium { background: #FF9800; }
.ub-low    { background: #4CAF50; }
</style>
""", unsafe_allow_html=True)

st.markdown('<div class="redis-header">🗄️ Redis Data Store</div>', unsafe_allow_html=True)
st.markdown('<div class="header-line"></div>', unsafe_allow_html=True)
st.markdown("**Browse all Gemini AI diagnosis responses stored in Redis (NoSQL key-value store)**")

if st.button("🔃 Refresh"):
    st.rerun()

st.divider()

# ╭─────────────────────────────────────╮
# │  CONNECTION STATUS                    │
# ╰─────────────────────────────────────╯
st.markdown("### 🔌 Redis Connection Status")

status = get_redis_status()
response_count = get_gemini_response_count()

if status["connected"]:
    st.markdown(f"""
    <div class="status-row">
        <div class="status-box s-connected"><div class="s-num">✅</div><div class="s-label">Connected</div></div>
        <div class="status-box s-version"><div class="s-num">{status.get('redis_version', 'N/A')}</div><div class="s-label">Redis Version</div></div>
        <div class="status-box s-memory"><div class="s-num">{status.get('used_memory_human', 'N/A')}</div><div class="s-label">Memory Used</div></div>
        <div class="status-box s-keys"><div class="s-num">{status.get('total_keys', 0)}</div><div class="s-label">Total Keys</div></div>
        <div class="status-box s-responses"><div class="s-num">{response_count}</div><div class="s-label">AI Responses</div></div>
    </div>
    """, unsafe_allow_html=True)
else:
    st.markdown(f"""
    <div class="status-row">
        <div class="status-box s-disconnected"><div class="s-num">❌</div><div class="s-label">Disconnected</div></div>
    </div>
    """, unsafe_allow_html=True)
    st.error("⚠️ Redis server is not running. Start it with `redis-server` and refresh this page.")
    st.info("""
    **How to start Redis:**
    - **Docker:** `docker run -d -p 6379:6379 --name redis redis`
    - **WSL:** `wsl sudo apt install redis-server -y && wsl redis-server --daemonize yes`
    - **Windows:** Download from https://github.com/tporadowski/redis/releases
    """)
    st.stop()

st.divider()

# ╭─────────────────────────────────────╮
# │  RESPONSES TABLE VIEW                │
# ╰─────────────────────────────────────╯
if response_count == 0:
    st.info("📭 No Gemini responses stored yet. Book an appointment from the Patient Portal to generate AI diagnoses.")
    st.stop()

st.markdown("### 📊 All Stored Responses")

# Filters
fc1, fc2, fc3 = st.columns(3)
with fc1:
    source_filter = st.selectbox("Source", ["All", "Gemini API", "Fallback"])
with fc2:
    urgency_filter = st.selectbox("Urgency", ["All", "High (8-10)", "Medium (4-7)", "Low (1-3)"])
with fc3:
    view_mode = st.selectbox("View", ["Cards", "Table"])

# Fetch data
all_responses = get_all_gemini_responses(limit=200)

# Apply filters
filtered = all_responses
if source_filter == "Gemini API":
    filtered = [r for r in filtered if r.get("source") == "gemini"]
elif source_filter == "Fallback":
    filtered = [r for r in filtered if r.get("source") == "fallback"]

if urgency_filter == "High (8-10)":
    filtered = [r for r in filtered if int(r.get("urgency_level", 0)) >= 8]
elif urgency_filter == "Medium (4-7)":
    filtered = [r for r in filtered if 4 <= int(r.get("urgency_level", 0)) <= 7]
elif urgency_filter == "Low (1-3)":
    filtered = [r for r in filtered if int(r.get("urgency_level", 0)) < 4]

st.markdown(f"**Showing {len(filtered)} of {len(all_responses)} responses**")

st.divider()

if not filtered:
    st.info("No responses match the selected filters.")
else:
    if view_mode == "Table":
        df = pd.DataFrame(filtered)
        col_order = [c for c in ['timestamp', 'source', 'predicted_disease', 'probability',
                                  'urgency_level', 'urgency_reason', 'symptom_text'] if c in df.columns]
        df = df[col_order]
        df.columns = [c.replace('_', ' ').title() for c in df.columns]
        st.dataframe(df, use_container_width=True, height=500)

    else:  # Cards view
        for i, resp in enumerate(filtered):
            urgency = int(resp.get("urgency_level", 0))
            source = resp.get("source", "gemini")
            card_class = "rc-gemini" if source == "gemini" else "rc-fallback"

            if urgency >= 8:
                ub_class, ub_label = "ub-high", "HIGH"
            elif urgency >= 4:
                ub_class, ub_label = "ub-medium", "MEDIUM"
            else:
                ub_class, ub_label = "ub-low", "LOW"

            source_emoji = "🤖" if source == "gemini" else "⚠️"

            with st.container():
                st.markdown(f'<div class="response-card {card_class}">', unsafe_allow_html=True)

                c1, c2 = st.columns([3, 1])
                with c1:
                    st.markdown(f"**#{len(filtered) - i}** — {resp.get('predicted_disease', 'N/A')}")
                    st.caption(f"🕐 {resp.get('timestamp', 'N/A')}  |  {source_emoji} Source: **{source.upper()}**")
                with c2:
                    st.markdown(f'<span class="urgency-badge {ub_class}">Urgency {urgency}/10 — {ub_label}</span>',
                                unsafe_allow_html=True)
                    st.markdown(f"**Confidence:** {resp.get('probability', 'N/A')}%")

                with st.expander("🔍 View Full Details"):
                    st.markdown(f"**Urgency Reason:** {resp.get('urgency_reason', 'N/A')}")

                    # Secondary conditions
                    secondary = resp.get("secondary_conditions", "[]")
                    if isinstance(secondary, str):
                        try:
                            secondary = json.loads(secondary)
                        except Exception:
                            secondary = []
                    if secondary:
                        st.markdown("**Alternative Diagnoses:**")
                        for cond in secondary:
                            st.markdown(f"- {cond.get('disease', '?')} ({cond.get('probability', '?')}%)")

                    st.markdown("**Patient Symptoms:**")
                    st.text(resp.get("symptom_text", "N/A"))

                    # Show raw Redis data
                    st.markdown("---")
                    st.caption("📦 Raw Redis Entry:")
                    st.json(resp)

                st.markdown('</div>', unsafe_allow_html=True)

st.divider()

# ╭─────────────────────────────────────╮
# │  REDIS COMMANDS USED                  │
# ╰─────────────────────────────────────╯
with st.expander("💾 Redis Commands & NoSQL Concepts"):
    st.markdown("""
    ### Redis Data Structures Used

    | Command | Purpose | Key |
    |---------|---------|-----|
    | `LPUSH` | Add new response to the front of the list | `gemini:responses` |
    | `LRANGE` | Retrieve responses (newest first) | `gemini:responses` |
    | `LTRIM` | Keep list capped at 500 entries | `gemini:responses` |
    | `LLEN` | Count total stored responses | `gemini:responses` |
    | `HSET` | Store individual response as a Hash | `gemini:response:<timestamp>` |
    | `PING` | Health check on startup | — |
    | `INFO` | Server stats (version, memory) | — |
    | `DBSIZE` | Total key count | — |

    ### Why Redis for AI Responses?
    - **Fast writes:** `LPUSH` is O(1) — no overhead compared to SQL INSERT
    - **Schema-free:** AI response structure can vary without migrations
    - **Built-in TTL:** Entries can auto-expire (not used here, but available)
    - **List as log:** Natural fit for chronological event storage
    - **Hybrid architecture:** Structured patient/appointment data stays in MySQL;
      flexible AI output goes to Redis
    """)

# ── Footer ──
st.markdown("---")
st.markdown(f"""
<div style='text-align:center; color:#888;'>
    Redis Data Store &nbsp;|&nbsp; {datetime.now().strftime('%B %d, %Y')} &nbsp;|&nbsp;
    Healthcare Appointment System
</div>
""", unsafe_allow_html=True)
