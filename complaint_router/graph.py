"""
LangGraph StateGraph — Complaint Router Agent
==============================================
Builds the complete graph with:
- 9 nodes
- Conditional edges for routing
- Retry loop for incomplete complaints
- MemorySaver for persistence
"""

from langgraph.graph        import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver

from complaint_router.state import ComplaintState
from complaint_router.nodes import (
    receive_complaint_node,
    analyze_complaint_node,
    classify_complaint_node,
    ask_more_information_node,
    route_to_department_node,
    generate_complaint_id_node,
    save_complaint_node,
    track_complaint_status_node,
    respond_to_citizen_node,
)

MAX_RETRIES = 3


# ─────────────────────────────────────────────────────────────
# Conditional Edge Router Functions
# ─────────────────────────────────────────────────────────────

def should_ask_more_info(state: ComplaintState) -> str:
    """
    After analyze_complaint: check if complaint is too vague.
    """
    if state.get("needs_more_info", False):
        return "ask_more_information"
    return "classify_complaint"


def route_after_classification(state: ComplaintState) -> str:
    """
    After classify_complaint: route based on category or request more info.

    Routing Map:
        Water Supply           → route_to_department
        Electricity            → route_to_department
        Roads & Infrastructure → route_to_department
        Sanitation             → route_to_department
        Public Safety          → route_to_department
        Unknown                → ask_more_information (loop)
    """
    needs_info  = state.get("needs_more_info", False)
    retry_count = state.get("retry_count", 0)
    category    = state.get("category", "Unknown")

    # Max retries exceeded — force route with Unknown category
    if retry_count >= MAX_RETRIES:
        return "route_to_department"

    # Complaint needs clarification
    if needs_info or category == "Unknown":
        return "ask_more_information"

    # Successfully classified — route to department
    return "route_to_department"


def route_after_ask_info(state: ComplaintState) -> str:
    """
    After ask_more_information:
    - If Streamlit will update complaint_text → loop back to classify
    - This edge is used to signal the graph to pause and wait for user input
    """
    # The graph returns to END here; Streamlit re-invokes with updated text
    return END


# ─────────────────────────────────────────────────────────────
# Build the Graph
# ─────────────────────────────────────────────────────────────

def build_graph():
    """
    Constructs and compiles the Complaint Router StateGraph.
    Returns a compiled LangGraph app with MemorySaver persistence.
    """
    # Initialize StateGraph with ComplaintState schema
    graph = StateGraph(ComplaintState)

    # ── Add Nodes ──────────────────────────────────────────────
    graph.add_node("receive_complaint",       receive_complaint_node)
    graph.add_node("analyze_complaint",       analyze_complaint_node)
    graph.add_node("classify_complaint",      classify_complaint_node)
    graph.add_node("ask_more_information",    ask_more_information_node)
    graph.add_node("route_to_department",     route_to_department_node)
    graph.add_node("generate_complaint_id",   generate_complaint_id_node)
    graph.add_node("save_complaint",          save_complaint_node)
    graph.add_node("track_complaint_status",  track_complaint_status_node)
    graph.add_node("respond_to_citizen",      respond_to_citizen_node)

    # ── Set Entry Point ────────────────────────────────────────
    graph.set_entry_point("receive_complaint")

    # ── Direct Edges ───────────────────────────────────────────
    graph.add_edge("receive_complaint",      "analyze_complaint")

    # ── Conditional Edge: After Analyze ───────────────────────
    graph.add_conditional_edges(
        "analyze_complaint",
        should_ask_more_info,
        {
            "ask_more_information": "ask_more_information",
            "classify_complaint":   "classify_complaint",
        }
    )

    # ── Conditional Edge: After Classify ──────────────────────
    # Core routing logic: category → department path
    graph.add_conditional_edges(
        "classify_complaint",
        route_after_classification,
        {
            "ask_more_information": "ask_more_information",  # ← LOOP BACK
            "route_to_department":  "route_to_department",
        }
    )

    # ── After Ask More Info: End (Streamlit re-invokes) ───────
    graph.add_edge("ask_more_information", END)

    # ── Linear Pipeline After Routing ─────────────────────────
    graph.add_edge("route_to_department",    "generate_complaint_id")
    graph.add_edge("generate_complaint_id",  "save_complaint")
    graph.add_edge("save_complaint",         "track_complaint_status")
    graph.add_edge("track_complaint_status", "respond_to_citizen")
    graph.add_edge("respond_to_citizen",     END)

    # ── Compile with MemorySaver ───────────────────────────────
    # MemorySaver persists state across invocations using thread_id
    # This enables: conversation history, past complaints, session continuity
    memory = MemorySaver()
    app    = graph.compile(checkpointer=memory)

    return app


# ─────────────────────────────────────────────────────────────
# Singleton app instance
# ─────────────────────────────────────────────────────────────
complaint_app = build_graph()
