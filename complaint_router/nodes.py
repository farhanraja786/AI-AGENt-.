"""
LangGraph Nodes for Complaint Router Agent
===========================================
9 nodes form the complete complaint processing pipeline:

1. receive_complaint       - Accept and initialize complaint
2. analyze_complaint       - Pre-process and check completeness
3. classify_complaint      - LLM classification with Pydantic output
4. ask_more_information    - Request clarification if vague
5. route_to_department     - Fetch department info via tool
6. generate_complaint_id   - Create unique complaint ID
7. save_complaint          - Persist to database
8. track_complaint_status  - Set/retrieve status
9. respond_to_citizen      - Construct final response
"""

import os
from datetime import datetime
from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langchain_core.messages import HumanMessage, SystemMessage

from complaint_router.state   import ComplaintState
from complaint_router.models  import ComplaintClassification
from complaint_router.tools   import (
    department_directory_tool,
    complaint_database_tool,
    generate_complaint_id,
)

load_dotenv()

# ─────────────────────────────────────────────────────────────
# Initialize LLM
# ─────────────────────────────────────────────────────────────
llm = ChatGroq(
    model="llama-3.1-8b-instant",
    temperature=0,
    api_key=os.getenv("GROQ_API_KEY"),
)

# LLM with structured output for classification
classifier_llm = llm.with_structured_output(ComplaintClassification)

MAX_RETRIES = 3  # Maximum clarification loops before escalation


# ─────────────────────────────────────────────────────────────
# NODE 1: Receive Complaint
# ─────────────────────────────────────────────────────────────
def receive_complaint_node(state: ComplaintState) -> ComplaintState:
    """
    First node: Accepts the citizen's complaint and initializes the state.
    Sets default values for all state fields.
    """
    history = state.get("conversation_history", [])
    history.append({
        "role":      "citizen",
        "content":   state.get("complaint_text", ""),
        "timestamp": datetime.now().strftime("%H:%M:%S")
    })

    return {
        **state,
        "category":             state.get("category", ""),
        "department":           state.get("department", ""),
        "complaint_id":         state.get("complaint_id", ""),
        "status":               state.get("status", ""),
        "needs_more_info":      state.get("needs_more_info", False),
        "retry_count":          state.get("retry_count", 0),
        "agent_response":       state.get("agent_response", ""),
        "department_contact":   state.get("department_contact", ""),
        "sla_days":             state.get("sla_days", 0),
        "error_message":        state.get("error_message", ""),
        "conversation_history": history,
    }


# ─────────────────────────────────────────────────────────────
# NODE 2: Analyze Complaint
# ─────────────────────────────────────────────────────────────
def analyze_complaint_node(state: ComplaintState) -> ComplaintState:
    """
    Pre-processes the complaint text:
    - Checks if text is meaningful (not just 1-2 words)
    - Cleans the text
    - Sets needs_more_info if complaint is trivially vague
    """
    text = state.get("complaint_text", "").strip()

    # Very short complaint — needs more info immediately
    if len(text.split()) < 4:
        return {
            **state,
            "needs_more_info": True,
        }

    return {
        **state,
        "complaint_text":  text,
        "needs_more_info": False,
    }


# ─────────────────────────────────────────────────────────────
# NODE 3: Classify Complaint
# ─────────────────────────────────────────────────────────────
def classify_complaint_node(state: ComplaintState) -> ComplaintState:
    """
    Uses LLM with Pydantic structured output to classify the complaint.
    Returns: category, department, confidence, needs_more_info, reasoning.
    """
    # Build conversation context for LLM
    conversation = state.get("conversation_history", [])
    context = "\n".join(
        f"{m['role'].upper()}: {m['content']}"
        for m in conversation
    )

    system_prompt = """You are an expert government complaint classifier.
Your job is to read a citizen complaint and classify it into exactly one category.

Categories and their departments:
- "Water Supply"           → Water & Sanitation Authority (WASA)
- "Electricity"            → Electricity Distribution Company (WAPDA/LESCO)
- "Roads & Infrastructure" → Road Maintenance Department / NHA
- "Sanitation"             → Municipal Corporation Sanitation Wing
- "Public Safety"          → Islamabad Capital Territory Police
- "Unknown"                → General Inquiry Office (use when complaint is too vague)

If the complaint lacks enough detail to classify properly, set needs_more_info = true
and provide a helpful clarifying_question to ask the citizen.

Be strict: only use "Unknown" when you truly cannot determine the category."""

    user_prompt = f"""Classify this complaint:

Conversation History:
{context}

Latest Complaint: {state.get('complaint_text', '')}"""

    try:
        result: ComplaintClassification = classifier_llm.invoke([
            SystemMessage(content=system_prompt),
            HumanMessage(content=user_prompt)
        ])

        return {
            **state,
            "category":       result.category,
            "department":     result.department,
            "needs_more_info": result.needs_more_info,
            # Store clarifying question for the ask_more_info node
            "agent_response": result.clarifying_question or "",
        }

    except Exception as e:
        return {
            **state,
            "category":       "Unknown",
            "department":     "General Inquiry Office",
            "needs_more_info": False,
            "error_message":  str(e),
        }


# ─────────────────────────────────────────────────────────────
# NODE 4: Ask for More Information
# ─────────────────────────────────────────────────────────────
def ask_more_information_node(state: ComplaintState) -> ComplaintState:
    """
    Generates a clarifying question when the complaint is unclear.
    Implements the retry loop guard (max MAX_RETRIES times).
    """
    retry_count = state.get("retry_count", 0) + 1

    # Use existing clarifying question from classifier, or generate one
    existing_question = state.get("agent_response", "")

    if existing_question and existing_question.strip():
        question = existing_question
    else:
        # Generate a generic clarifying question via LLM
        response = llm.invoke([
            SystemMessage(content="You are a helpful government complaint assistant."),
            HumanMessage(content=f"""The citizen said: "{state.get('complaint_text', '')}"

This is too vague to classify. Ask ONE specific, helpful follow-up question to understand:
1. What type of problem (water, electricity, road, sanitation, safety)?
2. Where exactly is the problem?
3. How long has it been occurring?

Keep your question short, friendly, and focused.""")
        ])
        question = response.content

    # Add agent question to conversation history
    history = state.get("conversation_history", [])
    history.append({
        "role":      "agent",
        "content":   question,
        "timestamp": datetime.now().strftime("%H:%M:%S")
    })

    return {
        **state,
        "agent_response":       question,
        "retry_count":          retry_count,
        "needs_more_info":      True,
        "conversation_history": history,
    }


# ─────────────────────────────────────────────────────────────
# NODE 5: Route to Department
# ─────────────────────────────────────────────────────────────
def route_to_department_node(state: ComplaintState) -> ComplaintState:
    """
    Uses the Department Directory Tool to fetch full department details
    based on the classified category.
    """
    category = state.get("category", "unknown")
    dept_info = department_directory_tool.invoke({"category": category})

    return {
        **state,
        "department":         dept_info["department"],
        "department_contact": dept_info["contact"],
        "sla_days":           dept_info["sla_days"],
    }


# ─────────────────────────────────────────────────────────────
# NODE 6: Generate Complaint ID
# ─────────────────────────────────────────────────────────────
def generate_complaint_id_node(state: ComplaintState) -> ComplaintState:
    """
    Generates a unique complaint ID in format: CMP-YYYY-CODE-NNNNN
    Example: CMP-2024-WTR-00342
    """
    category     = state.get("category", "Unknown")
    complaint_id = generate_complaint_id(category)

    return {
        **state,
        "complaint_id": complaint_id,
    }


# ─────────────────────────────────────────────────────────────
# NODE 7: Save Complaint
# ─────────────────────────────────────────────────────────────
def save_complaint_node(state: ComplaintState) -> ComplaintState:
    """
    Persists the complaint to the database using the Complaint Database Tool.
    """
    result = complaint_database_tool.invoke({
        "action": "save",
        "data": {
            "complaint_id":   state.get("complaint_id", ""),
            "citizen_name":   state.get("citizen_name", "Unknown"),
            "complaint_text": state.get("complaint_text", ""),
            "category":       state.get("category", "Unknown"),
            "department":     state.get("department", "General Inquiry Office"),
            "status":         "Received",
            "contact":        state.get("department_contact", "N/A"),
            "sla_days":       state.get("sla_days", 5),
        }
    })

    return {
        **state,
        "status":        "Received",
        "error_message": "" if result.get("success") else result.get("message", ""),
    }


# ─────────────────────────────────────────────────────────────
# NODE 8: Track Complaint Status
# ─────────────────────────────────────────────────────────────
def track_complaint_status_node(state: ComplaintState) -> ComplaintState:
    """
    Sets initial status based on complaint routing.
    For routed complaints: 'Assigned for Review'.
    For water/electricity/safety (urgent): 'In Progress'.
    """
    category = state.get("category", "").lower()
    urgent   = ["electricity", "public safety", "water supply"]

    if any(u in category for u in urgent):
        status = "Assigned for Review"
    else:
        status = "Received"

    # Update the database
    complaint_database_tool.invoke({
        "action": "update_status",
        "data": {
            "complaint_id": state.get("complaint_id", ""),
            "status":       status,
        }
    })

    return {
        **state,
        "status": status,
    }


# ─────────────────────────────────────────────────────────────
# NODE 9: Respond to Citizen
# ─────────────────────────────────────────────────────────────
def respond_to_citizen_node(state: ComplaintState) -> ComplaintState:
    """
    Constructs the final structured response to the citizen.
    Includes: complaint ID, department, status, contact info, SLA.
    """
    citizen_name = state.get("citizen_name", "Citizen")
    complaint_id = state.get("complaint_id", "N/A")
    category     = state.get("category", "N/A")
    department   = state.get("department", "N/A")
    status       = state.get("status", "Received")
    sla_days     = state.get("sla_days", 5)
    contact      = state.get("department_contact", "N/A")

    response = f"""✅ Dear {citizen_name}, your complaint has been successfully registered!

📋 Complaint Summary:
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🎫 Complaint ID    : {complaint_id}
📂 Category        : {category}
🏢 Department      : {department}
📊 Status          : {status}
⏱️  Resolution Time : Within {sla_days} business day(s)
📧 Department Email: {contact}
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Your complaint has been forwarded to the {department}.
You can track your complaint status anytime using your Complaint ID: {complaint_id}

Thank you for helping us improve civic services! 🏛️"""

    # Add to conversation history
    history = state.get("conversation_history", [])
    history.append({
        "role":      "agent",
        "content":   response,
        "timestamp": datetime.now().strftime("%H:%M:%S")
    })

    return {
        **state,
        "agent_response":       response,
        "conversation_history": history,
    }
