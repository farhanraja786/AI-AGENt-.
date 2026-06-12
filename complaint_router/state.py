"""
State Management for Complaint Router Agent
============================================
The ComplaintState TypedDict is the shared state object that flows through
every node in the LangGraph StateGraph. Each node reads from and writes to
this state, giving every node full context awareness.
"""

from typing import TypedDict, Optional, List


class ComplaintState(TypedDict):
    # Core complaint fields
    complaint_text: str          # Raw complaint text from the citizen
    category: str                # Classified category (e.g., "Water Supply")
    department: str              # Target department (e.g., "Water Department")
    complaint_id: str            # Unique complaint ID (e.g., "CMP-2024-WTR-00342")
    status: str                  # Current status ("Received", "In Review", "Resolved")
    needs_more_info: bool        # Flag: True if complaint needs follow-up clarification
    citizen_name: str            # Name of the citizen submitting the complaint

    # Extended fields for richer tracking
    retry_count: int             # Number of clarification attempts (loop guard)
    agent_response: str          # Final response message to the citizen
    department_contact: str      # Department contact info
    sla_days: int                # Expected resolution time in days
    conversation_history: List   # Full conversation history for memory
    error_message: str           # Error description if something goes wrong
