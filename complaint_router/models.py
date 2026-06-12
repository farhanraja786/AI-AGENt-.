"""
Structured Output Models (Pydantic)
=====================================
Pydantic models ensure the LLM always returns data in a validated,
predictable format — critical for reliable routing and database storage.

Without structured output: LLM might return "water issue", "Water Problem", "water" — inconsistent.
With Pydantic:             Always returns a validated Literal value — 100% reliable routing.
"""

from pydantic import BaseModel, Field
from typing import Literal, Optional


class ComplaintClassification(BaseModel):
    """
    Structured output for complaint classification.
    Used by the Classify Complaint node to ensure deterministic routing.
    """

    category: Literal[
        "Water Supply",
        "Electricity",
        "Roads & Infrastructure",
        "Sanitation",
        "Public Safety",
        "Unknown"
    ] = Field(
        description="The classified category of the citizen complaint"
    )

    department: str = Field(
        description="The specific government department responsible for handling this complaint"
    )

    confidence: float = Field(
        ge=0.0,
        le=1.0,
        description="Confidence score of the classification between 0.0 and 1.0"
    )

    needs_more_info: bool = Field(
        description="True if the complaint is too vague to classify and requires follow-up from the citizen"
    )

    clarifying_question: Optional[str] = Field(
        default=None,
        description="A question to ask the citizen if needs_more_info is True"
    )

    reasoning: str = Field(
        description="Brief explanation of why this category was assigned"
    )


class ComplaintStatus(BaseModel):
    """
    Structured output for complaint status queries.
    Ensures consistent status reporting to citizens.
    """

    complaint_id: str = Field(
        description="Unique complaint identifier in format CMP-YYYY-XXX-NNNNN"
    )

    status: Literal[
        "Received",
        "Assigned for Review",
        "In Progress",
        "Awaiting Citizen Response",
        "Escalated",
        "Resolved",
        "Closed"
    ] = Field(description="Current status of the complaint")

    department: str = Field(description="Department handling the complaint")

    estimated_resolution_days: int = Field(
        description="Expected number of days until resolution"
    )

    notes: Optional[str] = Field(
        default=None,
        description="Additional notes from the department"
    )
