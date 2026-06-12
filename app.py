"""
Complaint Router Agent — Streamlit Application
================================================
Government & Civic Services Complaint Management Portal

Features:
- Tab 1: Submit new complaint (with retry/clarification loop)
- Tab 2: Track complaint status by ID
- Tab 3: View complaint history by citizen name
- Sidebar: Citizen info, live demo scenarios
"""

import streamlit as st
import uuid
import time
from complaint_router.graph import complaint_app
from complaint_router.tools import (
    complaint_status_lookup_tool,
    complaint_database_tool,
)

# ─────────────────────────────────────────────────────────────
# Page Configuration
# ─────────────────────────────────────────────────────────────
st.set_page_config(
    page_title = "Citizen Complaint Portal | Government Services",
    page_icon  = "🏛️",
    layout     = "wide",
    initial_sidebar_state = "expanded",
)

# ─────────────────────────────────────────────────────────────
# Custom CSS — Premium Dark Theme
# ─────────────────────────────────────────────────────────────
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

    /* ── Global ──────────────────────────────────────── */
    html, body, [class*="css"] {
        font-family: 'Inter', sans-serif;
    }

    .stApp {
        background: linear-gradient(135deg, #0f1117 0%, #1a1f2e 50%, #0f1117 100%);
        min-height: 100vh;
    }

    /* ── Header Banner ──────────────────────────────── */
    .main-header {
        background: linear-gradient(135deg, #1e3a5f 0%, #0d47a1 50%, #1565c0 100%);
        border-radius: 16px;
        padding: 2rem 2.5rem;
        margin-bottom: 1.5rem;
        border: 1px solid rgba(100, 160, 255, 0.2);
        box-shadow: 0 8px 32px rgba(13, 71, 161, 0.3);
        text-align: center;
    }

    .main-header h1 {
        color: #ffffff;
        font-size: 2.2rem;
        font-weight: 700;
        margin: 0;
        letter-spacing: -0.5px;
    }

    .main-header p {
        color: rgba(255,255,255,0.75);
        font-size: 1rem;
        margin: 0.5rem 0 0 0;
    }

    /* ── Stat Cards ─────────────────────────────────── */
    .stat-card {
        background: linear-gradient(135deg, #1a2332 0%, #1e2d42 100%);
        border: 1px solid rgba(100, 160, 255, 0.15);
        border-radius: 12px;
        padding: 1.2rem 1.5rem;
        text-align: center;
        transition: transform 0.2s ease, box-shadow 0.2s ease;
    }

    .stat-card:hover {
        transform: translateY(-3px);
        box-shadow: 0 8px 24px rgba(13, 71, 161, 0.25);
    }

    .stat-card .value {
        font-size: 1.8rem;
        font-weight: 700;
        color: #64b5f6;
    }

    .stat-card .label {
        font-size: 0.8rem;
        color: rgba(255,255,255,0.55);
        text-transform: uppercase;
        letter-spacing: 1px;
        margin-top: 0.25rem;
    }

    /* ── Result Card ─────────────────────────────────── */
    .result-card {
        background: linear-gradient(135deg, #0a2a1a 0%, #0d3b22 100%);
        border: 1px solid rgba(76, 175, 80, 0.3);
        border-radius: 14px;
        padding: 1.5rem 2rem;
        margin: 1rem 0;
        animation: fadeIn 0.5s ease;
    }

    .result-card h3 {
        color: #81c784;
        margin-top: 0;
    }

    .info-row {
        display: flex;
        align-items: center;
        padding: 0.5rem 0;
        border-bottom: 1px solid rgba(255,255,255,0.05);
        font-size: 0.95rem;
    }

    .info-row .info-label {
        color: rgba(255,255,255,0.5);
        width: 160px;
        font-size: 0.85rem;
        text-transform: uppercase;
        letter-spacing: 0.5px;
    }

    .info-row .info-value {
        color: #ffffff;
        font-weight: 500;
        flex: 1;
    }

    /* ── Clarification Card ──────────────────────────── */
    .clarification-card {
        background: linear-gradient(135deg, #1a1500 0%, #2a2200 100%);
        border: 1px solid rgba(255, 193, 7, 0.3);
        border-radius: 14px;
        padding: 1.5rem 2rem;
        margin: 1rem 0;
        animation: fadeIn 0.4s ease;
    }

    .clarification-card h3 {
        color: #ffd54f;
        margin-top: 0;
    }

    /* ── Status Badge ────────────────────────────────── */
    .status-received    { color: #64b5f6; font-weight: 600; }
    .status-assigned    { color: #ffb74d; font-weight: 600; }
    .status-progress    { color: #81c784; font-weight: 600; }
    .status-resolved    { color: #a5d6a7; font-weight: 600; }

    /* ── Sidebar ─────────────────────────────────────── */
    section[data-testid="stSidebar"] {
        background: linear-gradient(180deg, #0d1626 0%, #111827 100%);
        border-right: 1px solid rgba(100, 160, 255, 0.1);
    }

    .sidebar-section {
        background: rgba(30, 60, 100, 0.2);
        border: 1px solid rgba(100, 160, 255, 0.1);
        border-radius: 10px;
        padding: 1rem;
        margin-bottom: 1rem;
    }

    /* ── Complaint History ───────────────────────────── */
    .history-item {
        background: linear-gradient(135deg, #1a2332 0%, #1e2d42 100%);
        border: 1px solid rgba(100, 160, 255, 0.12);
        border-radius: 10px;
        padding: 1rem 1.25rem;
        margin-bottom: 0.75rem;
        transition: border-color 0.2s ease;
    }

    .history-item:hover {
        border-color: rgba(100, 160, 255, 0.35);
    }

    /* ── Animation ───────────────────────────────────── */
    @keyframes fadeIn {
        from { opacity: 0; transform: translateY(10px); }
        to   { opacity: 1; transform: translateY(0); }
    }

    @keyframes pulse {
        0%, 100% { opacity: 1; }
        50%       { opacity: 0.6; }
    }

    .processing {
        animation: pulse 1.5s infinite;
        color: #64b5f6;
        font-weight: 500;
    }

    /* ── Button Overrides ────────────────────────────── */
    .stButton > button {
        background: linear-gradient(135deg, #1565c0 0%, #0d47a1 100%) !important;
        color: white !important;
        border: none !important;
        border-radius: 8px !important;
        font-weight: 600 !important;
        padding: 0.6rem 1.5rem !important;
        transition: all 0.2s ease !important;
        box-shadow: 0 4px 12px rgba(13, 71, 161, 0.35) !important;
    }

    .stButton > button:hover {
        background: linear-gradient(135deg, #1976d2 0%, #1565c0 100%) !important;
        transform: translateY(-1px) !important;
        box-shadow: 0 6px 18px rgba(13, 71, 161, 0.45) !important;
    }

    /* ── Input Overrides ─────────────────────────────── */
    .stTextInput > div > div > input,
    .stTextArea > div > div > textarea {
        background: rgba(30, 45, 66, 0.8) !important;
        border: 1px solid rgba(100, 160, 255, 0.2) !important;
        color: white !important;
        border-radius: 8px !important;
    }

    .stTextInput > div > div > input:focus,
    .stTextArea > div > div > textarea:focus {
        border-color: rgba(100, 160, 255, 0.5) !important;
        box-shadow: 0 0 0 2px rgba(100, 160, 255, 0.1) !important;
    }

    /* ── Tab Overrides ───────────────────────────────── */
    .stTabs [data-baseweb="tab-list"] {
        background: rgba(26, 35, 50, 0.8);
        border-radius: 10px;
        padding: 4px;
        gap: 4px;
        border: 1px solid rgba(100, 160, 255, 0.1);
    }

    .stTabs [data-baseweb="tab"] {
        border-radius: 7px;
        color: rgba(255,255,255,0.6);
        font-weight: 500;
    }

    .stTabs [aria-selected="true"] {
        background: linear-gradient(135deg, #1565c0, #0d47a1) !important;
        color: white !important;
    }

    /* ── Expander ────────────────────────────────────── */
    .streamlit-expanderHeader {
        background: rgba(26, 35, 50, 0.6) !important;
        border-radius: 8px !important;
        color: rgba(255,255,255,0.8) !important;
    }

    /* ── Divider ─────────────────────────────────────── */
    hr { border-color: rgba(100, 160, 255, 0.1) !important; }

    /* ── Metric ──────────────────────────────────────── */
    [data-testid="metric-container"] {
        background: rgba(26, 35, 50, 0.6);
        border: 1px solid rgba(100, 160, 255, 0.12);
        border-radius: 10px;
        padding: 0.75rem 1rem;
    }
</style>
""", unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────
# Session State Init
# ─────────────────────────────────────────────────────────────
if "thread_id"            not in st.session_state:
    st.session_state.thread_id            = str(uuid.uuid4())
if "conversation_history" not in st.session_state:
    st.session_state.conversation_history = []
if "last_result"          not in st.session_state:
    st.session_state.last_result          = None
if "waiting_for_info"     not in st.session_state:
    st.session_state.waiting_for_info     = False
if "clarification_q"      not in st.session_state:
    st.session_state.clarification_q      = ""
if "current_state"        not in st.session_state:
    st.session_state.current_state        = {}


# ─────────────────────────────────────────────────────────────
# Header
# ─────────────────────────────────────────────────────────────
st.markdown("""
<div class="main-header">
    <h1>🏛️ Government Citizen Complaint Portal</h1>
    <p>Powered by LangGraph AI Agent &nbsp;|&nbsp; Submit • Route • Track</p>
</div>
""", unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────
# Live Stats Row
# ─────────────────────────────────────────────────────────────
all_records = complaint_database_tool.invoke({"action": "get_all", "data": {}})
total       = all_records.get("count", 0)
complaints  = all_records.get("complaints", [])
resolved    = sum(1 for c in complaints if c.get("status") == "Resolved")
in_progress = sum(1 for c in complaints if c.get("status") in ["In Progress", "Assigned for Review"])

col1, col2, col3, col4 = st.columns(4)
with col1:
    st.markdown(f'<div class="stat-card"><div class="value">{total}</div><div class="label">Total Complaints</div></div>', unsafe_allow_html=True)
with col2:
    st.markdown(f'<div class="stat-card"><div class="value">{total - resolved}</div><div class="label">Open Cases</div></div>', unsafe_allow_html=True)
with col3:
    st.markdown(f'<div class="stat-card"><div class="value">{in_progress}</div><div class="label">In Progress</div></div>', unsafe_allow_html=True)
with col4:
    st.markdown(f'<div class="stat-card"><div class="value">{resolved}</div><div class="label">Resolved</div></div>', unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────
# Sidebar — Citizen Info & Demo
# ─────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("## 👤 Citizen Information")

    citizen_name = st.text_input(
        "Full Name",
        placeholder="e.g., Ahmed Khan",
        key="citizen_name_input"
    )

    st.markdown("---")
    st.markdown("## 🎬 Demo Scenarios")
    st.markdown("Click to auto-fill a demo complaint:")

    demo1 = st.button("💧 Water Supply Demo", use_container_width=True)
    demo2 = st.button("🛣️ Pothole / Road Demo", use_container_width=True)
    demo3 = st.button("⚡ Street Light Demo", use_container_width=True)
    demo4 = st.button("🗑️ Garbage Demo", use_container_width=True)
    demo5 = st.button("🚔 Safety Demo", use_container_width=True)

    st.markdown("---")
    st.markdown("## 🔑 Session")
    st.caption(f"Thread ID: `{st.session_state.thread_id[:8]}...`")

    if st.button("🔄 New Session", use_container_width=True):
        st.session_state.thread_id            = str(uuid.uuid4())
        st.session_state.conversation_history = []
        st.session_state.last_result          = None
        st.session_state.waiting_for_info     = False
        st.session_state.clarification_q      = ""
        st.session_state.current_state        = {}
        st.rerun()

    st.markdown("---")
    st.markdown("## ℹ️ About")
    st.markdown("""
    **Complaint Router Agent** uses:
    - 🤖 **LangGraph** StateGraph
    - 🔀 **Conditional Edges** for routing
    - 🔁 **Retry Loop** for clarity
    - 🛠️ **3 Tools** for data ops
    - 🧩 **MemorySaver** for memory
    - 📐 **Pydantic** structured output
    """)

    st.markdown("---")
    st.markdown(
        "<div style='text-align:center; color: rgba(255,255,255,0.3); font-size:0.75rem;'>"
        "Government & Civic Services<br>LangGraph AI Agent v1.0"
        "</div>",
        unsafe_allow_html=True
    )


# ─────────────────────────────────────────────────────────────
# Demo Scenario Pre-fills
# ─────────────────────────────────────────────────────────────
demo_text = ""
if demo1:
    demo_text = "My area has not received water supply for three days. We are in Sector G-8, Islamabad."
elif demo2:
    demo_text = "There is a huge pothole on Main Road near Blue Area causing traffic issues and accidents."
elif demo3:
    demo_text = "Street lights are not working in Sector G-8 for the past week. It is very dangerous at night."
elif demo4:
    demo_text = "Garbage has not been collected in our street for 5 days. It is causing a health hazard in F-7."
elif demo5:
    demo_text = "There are suspicious individuals near the park in G-9 at night. We need police patrol urgently."


# ─────────────────────────────────────────────────────────────
# Main Tabs
# ─────────────────────────────────────────────────────────────
tab1, tab2, tab3 = st.tabs([
    "📝  Submit Complaint",
    "🔍  Track Status",
    "📋  Complaint History"
])


# ════════════════════════════════════════════════════════════
# TAB 1 — SUBMIT COMPLAINT
# ════════════════════════════════════════════════════════════
with tab1:
    st.markdown("### 📝 Submit a New Complaint")
    st.caption("Describe your issue in natural language — our AI will classify and route it automatically.")

    # ── Complaint Input ────────────────────────────────────
    complaint_text = st.text_area(
        "Describe your complaint",
        value=demo_text if demo_text else (
            st.session_state.get("prefill_text", "")
        ),
        placeholder=(
            "Example: My area has not received water supply for three days. "
            "The area is Sector G-8, Islamabad."
        ),
        height=130,
        key="complaint_input"
    )

    col_btn1, col_btn2 = st.columns([2, 5])
    with col_btn1:
        submit_btn = st.button(
            "🚀 Submit Complaint",
            type    = "primary",
            use_container_width = True,
            disabled = not complaint_text.strip()
        )

    # ── Process Complaint ──────────────────────────────────
    if submit_btn:
        if not citizen_name.strip():
            st.warning("⚠️ Please enter your name in the sidebar before submitting.")
        else:
            # Add citizen message to history
            st.session_state.conversation_history.append({
                "role":    "citizen",
                "content": complaint_text.strip()
            })

            with st.spinner("🤖 AI Agent is analyzing and routing your complaint..."):
                # Build invoke config with thread_id for MemorySaver
                config = {
                    "configurable": {
                        "thread_id": st.session_state.thread_id
                    }
                }

                # Build input state
                input_state = {
                    "complaint_text":       complaint_text.strip(),
                    "citizen_name":         citizen_name.strip(),
                    "category":             "",
                    "department":           "",
                    "complaint_id":         "",
                    "status":               "",
                    "needs_more_info":      False,
                    "retry_count":          st.session_state.current_state.get("retry_count", 0),
                    "agent_response":       "",
                    "department_contact":   "",
                    "sla_days":             0,
                    "error_message":        "",
                    "conversation_history": st.session_state.conversation_history,
                }

                # Invoke the LangGraph agent
                result = complaint_app.invoke(input_state, config=config)
                st.session_state.last_result  = result
                st.session_state.current_state = result

            time.sleep(0.3)  # Brief pause for UX

            # ── Agent needs more info (loop) ───────────────
            if result.get("needs_more_info", False) and not result.get("complaint_id"):
                st.session_state.waiting_for_info = True
                st.session_state.clarification_q  = result.get("agent_response", "")

                st.markdown(f"""
                <div class="clarification-card">
                    <h3>🤔 Need More Information</h3>
                    <p style="color: rgba(255,255,255,0.85); font-size: 1rem; margin: 0;">
                        {result.get("agent_response", "Could you please provide more details about your complaint?")}
                    </p>
                </div>
                """, unsafe_allow_html=True)

            # ── Complaint Successfully Routed ──────────────
            elif result.get("complaint_id"):
                st.session_state.waiting_for_info = False

                # Add agent response to history
                st.session_state.conversation_history.append({
                    "role":    "agent",
                    "content": result.get("agent_response", "")
                })

                # Success banner
                st.success("✅ Complaint Submitted & Routed Successfully!")

                # Metrics row
                m1, m2, m3 = st.columns(3)
                m1.metric("🎫 Complaint ID", result.get("complaint_id", "N/A"))
                m2.metric("📊 Status",        result.get("status", "N/A"))
                m3.metric("⏱️ Resolution",    f"{result.get('sla_days', '?')} day(s)")

                # Details card
                st.markdown(f"""
                <div class="result-card">
                    <h3>✅ Complaint Registered</h3>
                    <div class="info-row">
                        <span class="info-label">🎫 Complaint ID</span>
                        <span class="info-value">{result.get("complaint_id", "N/A")}</span>
                    </div>
                    <div class="info-row">
                        <span class="info-label">📂 Category</span>
                        <span class="info-value">{result.get("category", "N/A")}</span>
                    </div>
                    <div class="info-row">
                        <span class="info-label">🏢 Department</span>
                        <span class="info-value">{result.get("department", "N/A")}</span>
                    </div>
                    <div class="info-row">
                        <span class="info-label">📊 Status</span>
                        <span class="info-value">{result.get("status", "N/A")}</span>
                    </div>
                    <div class="info-row">
                        <span class="info-label">📧 Contact</span>
                        <span class="info-value">{result.get("department_contact", "N/A")}</span>
                    </div>
                    <div class="info-row" style="border-bottom: none;">
                        <span class="info-label">⏱️ SLA</span>
                        <span class="info-value">{result.get("sla_days", "?")} business day(s)</span>
                    </div>
                </div>
                """, unsafe_allow_html=True)

                # Agent response
                st.markdown("#### 🤖 Agent Response")
                st.code(result.get("agent_response", ""), language=None)

            else:
                st.error(f"❌ {result.get('error_message', 'An unexpected error occurred. Please try again.')}")

    # ── Clarification Loop Input ────────────────────────────
    if st.session_state.waiting_for_info:
        st.markdown("---")
        st.markdown("**💬 Please provide more details:**")
        more_info = st.text_area(
            "Your answer",
            placeholder="Provide more specific details about your complaint...",
            height=100,
            key="more_info_input"
        )
        send_btn = st.button("📤 Send Answer", type="primary")

        if send_btn and more_info.strip():
            # Append new info to existing complaint text
            updated_text = (
                st.session_state.current_state.get("complaint_text", "") +
                " " + more_info.strip()
            )
            # Store prefill and rerun
            st.session_state.prefill_text    = updated_text
            st.session_state.waiting_for_info = False
            st.session_state.conversation_history.append({
                "role":    "citizen",
                "content": more_info.strip()
            })
            st.rerun()

    # ── Conversation History Display ────────────────────────
    if st.session_state.conversation_history:
        with st.expander("💬 Conversation History", expanded=False):
            for msg in st.session_state.conversation_history:
                role    = msg.get("role", "unknown")
                content = msg.get("content", "")
                icon    = "👤" if role == "citizen" else "🤖"
                color   = "#64b5f6" if role == "agent" else "#a5d6a7"
                st.markdown(
                    f"<div style='padding:0.5rem; margin:0.3rem 0; "
                    f"border-left: 3px solid {color}; "
                    f"padding-left: 0.75rem; "
                    f"color: rgba(255,255,255,0.85);'>"
                    f"<strong style='color:{color};'>{icon} {role.capitalize()}</strong><br>{content}"
                    f"</div>",
                    unsafe_allow_html=True
                )


# ════════════════════════════════════════════════════════════
# TAB 2 — TRACK STATUS
# ════════════════════════════════════════════════════════════
with tab2:
    st.markdown("### 🔍 Track Your Complaint Status")
    st.caption("Enter your Complaint ID to get a real-time status update.")

    complaint_id_input = st.text_input(
        "Complaint ID",
        placeholder="e.g., CMP-2024-WTR-00342",
        key="track_id_input"
    )

    # Auto-fill from last submitted complaint
    if st.session_state.last_result and st.session_state.last_result.get("complaint_id"):
        last_id = st.session_state.last_result.get("complaint_id")
        st.caption(f"💡 Your last complaint ID: `{last_id}`")
        if st.button(f"Track: {last_id}", use_container_width=False):
            complaint_id_input = last_id

    track_btn = st.button("🔎 Check Status", type="primary", key="track_btn")

    if track_btn and complaint_id_input.strip():
        with st.spinner("Fetching complaint status..."):
            status_result = complaint_status_lookup_tool.invoke({
                "complaint_id": complaint_id_input.strip()
            })

        if status_result.get("error"):
            st.error(f"❌ {status_result.get('message', 'Complaint not found.')}")
        else:
            # Color-code status
            status = status_result.get("status", "Unknown")
            status_class = {
                "Received":            "status-received",
                "Assigned for Review": "status-assigned",
                "In Progress":         "status-progress",
                "Resolved":            "status-resolved",
            }.get(status, "status-received")

            st.markdown(f"""
            <div class="result-card">
                <h3>📋 Complaint Status Report</h3>
                <div class="info-row">
                    <span class="info-label">🎫 Complaint ID</span>
                    <span class="info-value">{status_result.get("complaint_id", "N/A")}</span>
                </div>
                <div class="info-row">
                    <span class="info-label">👤 Citizen</span>
                    <span class="info-value">{status_result.get("citizen_name", "N/A")}</span>
                </div>
                <div class="info-row">
                    <span class="info-label">📂 Category</span>
                    <span class="info-value">{status_result.get("category", "N/A")}</span>
                </div>
                <div class="info-row">
                    <span class="info-label">🏢 Department</span>
                    <span class="info-value">{status_result.get("department", "N/A")}</span>
                </div>
                <div class="info-row">
                    <span class="info-label">📊 Status</span>
                    <span class="info-value {status_class}">{status}</span>
                </div>
                <div class="info-row">
                    <span class="info-label">📅 Submitted</span>
                    <span class="info-value">{status_result.get("submitted_on", "N/A")}</span>
                </div>
                <div class="info-row">
                    <span class="info-label">🔄 Last Updated</span>
                    <span class="info-value">{status_result.get("last_updated", "N/A")}</span>
                </div>
                <div class="info-row" style="border-bottom:none;">
                    <span class="info-label">⏱️ SLA</span>
                    <span class="info-value">{status_result.get("sla_days", "?")} business day(s)</span>
                </div>
            </div>
            """, unsafe_allow_html=True)

            st.markdown("**📝 Original Complaint:**")
            st.info(status_result.get("complaint_text", "N/A"))

    elif track_btn:
        st.warning("⚠️ Please enter a Complaint ID to search.")


# ════════════════════════════════════════════════════════════
# TAB 3 — COMPLAINT HISTORY
# ════════════════════════════════════════════════════════════
with tab3:
    st.markdown("### 📋 Complaint History")
    st.caption("View all complaints submitted under your name.")

    search_name = st.text_input(
        "Search by Citizen Name",
        value=citizen_name if citizen_name else "",
        placeholder="Enter citizen name...",
        key="history_search"
    )

    col_a, col_b = st.columns([2, 5])
    with col_a:
        search_btn = st.button("🔍 Search History", type="primary", use_container_width=True)
    with col_b:
        view_all_btn = st.button("📋 View All Complaints", use_container_width=True)

    # ── Search History ─────────────────────────────────────
    if search_btn and search_name.strip():
        result = complaint_database_tool.invoke({
            "action": "get_history",
            "data":   {"citizen_name": search_name.strip()}
        })

        records = result.get("complaints", [])
        count   = result.get("count", 0)

        st.markdown(f"**{count} complaint(s) found for '{search_name}'**")

        if not records:
            st.info("🔎 No complaints found. Submit a complaint in the first tab.")
        else:
            for rec in records:
                status       = rec.get("status", "Unknown")
                status_emoji = {
                    "Received":            "🔵",
                    "Assigned for Review": "🟡",
                    "In Progress":         "🟢",
                    "Resolved":            "✅",
                    "Closed":              "⚫",
                }.get(status, "⚪")

                with st.expander(
                    f"{status_emoji} {rec.get('complaint_id', 'N/A')} "
                    f"— {rec.get('category', 'N/A')} "
                    f"({status})"
                ):
                    col_x, col_y = st.columns(2)
                    with col_x:
                        st.markdown(f"**📂 Category:** {rec.get('category', 'N/A')}")
                        st.markdown(f"**🏢 Department:** {rec.get('department', 'N/A')}")
                        st.markdown(f"**📊 Status:** {status}")
                    with col_y:
                        st.markdown(f"**📅 Submitted:** {rec.get('created_at', 'N/A')}")
                        st.markdown(f"**🔄 Updated:** {rec.get('updated_at', 'N/A')}")
                        st.markdown(f"**⏱️ SLA:** {rec.get('sla_days', '?')} day(s)")

                    st.markdown("**📝 Complaint:**")
                    st.info(rec.get("complaint_text", "N/A"))

    # ── View All ───────────────────────────────────────────
    elif view_all_btn:
        all_result = complaint_database_tool.invoke({
            "action": "get_all",
            "data":   {}
        })
        all_recs = all_result.get("complaints", [])

        st.markdown(f"**{len(all_recs)} total complaint(s) in the system**")

        if not all_recs:
            st.info("📭 No complaints submitted yet.")
        else:
            # Summary table
            import pandas as pd
            df = pd.DataFrame([{
                "Complaint ID": r.get("complaint_id", ""),
                "Citizen":      r.get("citizen_name", ""),
                "Category":     r.get("category", ""),
                "Department":   r.get("department", ""),
                "Status":       r.get("status", ""),
                "Submitted":    r.get("created_at", ""),
            } for r in all_recs])

            st.dataframe(
                df,
                use_container_width = True,
                hide_index          = True,
            )
