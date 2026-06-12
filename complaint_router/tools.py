"""
Tools for Complaint Router Agent
==================================
Three specialized tools extend the agent's capabilities:

Tool 1: Department Directory Tool  - Maps categories to departments
Tool 2: Complaint Status Lookup    - Retrieves status by complaint ID
Tool 3: Complaint Database Tool    - Stores and retrieves complaint records
"""

import uuid
import json
import os
from datetime import datetime
from langchain_core.tools import tool

# ─────────────────────────────────────────────────────────────
# In-Memory Complaint Database (for demo; replace with real DB)
# ─────────────────────────────────────────────────────────────
DB_FILE = "complaints_db.json"


def _load_db() -> dict:
    """Load the in-file complaint database."""
    if os.path.exists(DB_FILE):
        with open(DB_FILE, "r") as f:
            return json.load(f)
    return {}


def _save_db(db: dict):
    """Persist the complaint database to file."""
    with open(DB_FILE, "w") as f:
        json.dump(db, f, indent=2)


# ─────────────────────────────────────────────────────────────
# TOOL 1: Department Directory Tool
# ─────────────────────────────────────────────────────────────
DEPARTMENT_DIRECTORY = {
    "water supply": {
        "department":  "Water & Sanitation Authority (WASA)",
        "contact":     "water@govt.pk",
        "phone":       "051-111-927-927",
        "sla_days":    3,
        "code":        "WTR"
    },
    "electricity": {
        "department":  "Electricity Distribution Company (WAPDA/LESCO)",
        "contact":     "electricity@govt.pk",
        "phone":       "118",
        "sla_days":    2,
        "code":        "ELC"
    },
    "roads & infrastructure": {
        "department":  "Road Maintenance Department / NHA",
        "contact":     "roads@govt.pk",
        "phone":       "051-111-645-645",
        "sla_days":    7,
        "code":        "RD"
    },
    "sanitation": {
        "department":  "Municipal Corporation Sanitation Wing",
        "contact":     "sanitation@municipality.pk",
        "phone":       "1139",
        "sla_days":    1,
        "code":        "SAN"
    },
    "public safety": {
        "department":  "Islamabad Capital Territory Police",
        "contact":     "safety@ictp.gov.pk",
        "phone":       "15",
        "sla_days":    1,
        "code":        "SAF"
    },
    "unknown": {
        "department":  "General Inquiry Office",
        "contact":     "inquiry@govt.pk",
        "phone":       "111-000-000",
        "sla_days":    5,
        "code":        "GEN"
    }
}


@tool
def department_directory_tool(category: str) -> dict:
    """
    Maps a complaint category to the responsible government department.

    Args:
        category: The complaint category string (e.g., 'Water Supply', 'Electricity').

    Returns:
        A dictionary with department name, contact info, phone number,
        expected SLA in days, and a short department code.
    """
    key = category.lower().strip()
    info = DEPARTMENT_DIRECTORY.get(key, DEPARTMENT_DIRECTORY["unknown"])
    return {
        "category":    category,
        "department":  info["department"],
        "contact":     info["contact"],
        "phone":       info["phone"],
        "sla_days":    info["sla_days"],
        "code":        info["code"]
    }


# ─────────────────────────────────────────────────────────────
# TOOL 2: Complaint Status Lookup Tool
# ─────────────────────────────────────────────────────────────
@tool
def complaint_status_lookup_tool(complaint_id: str) -> dict:
    """
    Retrieves the current status of a complaint using its unique Complaint ID.

    Args:
        complaint_id: The unique complaint identifier (e.g., 'CMP-2024-WTR-00342').

    Returns:
        A dictionary with status, department, assigned officer, timestamps,
        and estimated resolution date. Returns an error dict if not found.
    """
    db = _load_db()

    if complaint_id not in db:
        return {
            "error": True,
            "message": f"No complaint found with ID: {complaint_id}. "
                       f"Please check the ID and try again."
        }

    record = db[complaint_id]
    return {
        "error":              False,
        "complaint_id":       record["complaint_id"],
        "citizen_name":       record["citizen_name"],
        "category":           record["category"],
        "department":         record["department"],
        "status":             record["status"],
        "complaint_text":     record["complaint_text"],
        "submitted_on":       record["created_at"],
        "last_updated":       record.get("updated_at", record["created_at"]),
        "sla_days":           record.get("sla_days", 5),
        "contact":            record.get("contact", "N/A"),
    }


# ─────────────────────────────────────────────────────────────
# TOOL 3: Complaint Database Tool
# ─────────────────────────────────────────────────────────────
@tool
def complaint_database_tool(action: str, data: dict) -> dict:
    """
    Manages complaint records in the persistent JSON database.

    Args:
        action: One of 'save', 'update_status', 'get_history', 'get_all'.
        data:   Dictionary containing the relevant fields for the action.

    Returns:
        Result dictionary confirming the operation or returning records.

    Actions:
        - save:          Saves a new complaint record.
        - update_status: Updates the status of an existing complaint.
        - get_history:   Returns all complaints for a given citizen_name.
        - get_all:       Returns all complaint records.
    """
    db = _load_db()

    if action == "save":
        complaint_id = data["complaint_id"]
        db[complaint_id] = {
            "complaint_id":   complaint_id,
            "citizen_name":   data.get("citizen_name", "Unknown"),
            "complaint_text": data.get("complaint_text", ""),
            "category":       data.get("category", "Unknown"),
            "department":     data.get("department", "General Inquiry Office"),
            "status":         data.get("status", "Received"),
            "contact":        data.get("contact", "N/A"),
            "sla_days":       data.get("sla_days", 5),
            "created_at":     datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "updated_at":     datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        }
        _save_db(db)
        return {"success": True, "message": f"Complaint {complaint_id} saved successfully."}

    elif action == "update_status":
        complaint_id = data.get("complaint_id")
        if complaint_id not in db:
            return {"success": False, "message": f"Complaint {complaint_id} not found."}
        db[complaint_id]["status"]     = data.get("status", db[complaint_id]["status"])
        db[complaint_id]["updated_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        _save_db(db)
        return {"success": True, "message": f"Status updated to '{data['status']}'."}

    elif action == "get_history":
        citizen = data.get("citizen_name", "").lower()
        records = [
            v for v in db.values()
            if v.get("citizen_name", "").lower() == citizen
        ]
        records.sort(key=lambda x: x["created_at"], reverse=True)
        return {"success": True, "complaints": records, "count": len(records)}

    elif action == "get_all":
        all_records = list(db.values())
        all_records.sort(key=lambda x: x["created_at"], reverse=True)
        return {"success": True, "complaints": all_records, "count": len(all_records)}

    return {"success": False, "message": f"Unknown action: {action}"}


# ─────────────────────────────────────────────────────────────
# Helper: Generate Unique Complaint ID
# ─────────────────────────────────────────────────────────────
def generate_complaint_id(category: str) -> str:
    """
    Generates a unique complaint ID in format: CMP-YYYY-CODE-NNNNN
    Example: CMP-2024-WTR-00342
    """
    year = datetime.now().year
    key  = category.lower().strip()
    info = DEPARTMENT_DIRECTORY.get(key, DEPARTMENT_DIRECTORY["unknown"])
    code = info["code"]
    uid  = str(uuid.uuid4().int)[:5].zfill(5)
    return f"CMP-{year}-{code}-{uid}"
