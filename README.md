# 🏛️ Complaint Router Agent — Government & Civic Services

> An AI-powered LangGraph agent that helps citizens submit complaints and automatically routes them to the correct government department — with real-time status tracking.

---

## 📁 Project Structure

```
AI-AGENT/
├── complaint_router/
│   ├── __init__.py      # Package init
│   ├── state.py         # ComplaintState TypedDict
│   ├── models.py        # Pydantic structured output models
│   ├── tools.py         # 3 LangGraph tools
│   ├── nodes.py         # 9 graph nodes
│   └── graph.py         # StateGraph + conditional edges + MemorySaver
├── app.py               # Streamlit UI
├── requirements.txt
├── .env.example
└── README.md
```

---

## ⚙️ Setup & Installation

### 1. Clone / Open Project
```bash
cd AI-AGENT
```

### 2. Create Virtual Environment
```bash
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # Mac/Linux
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Configure API Key
```bash
copy .env.example .env
```
Open `.env` and set your OpenAI API key:
```
OPENAI_API_KEY=sk-...your-key-here...
OPENAI_MODEL=gpt-4o-mini
```

### 5. Run the App
```bash
streamlit run app.py
```

---

## 🚀 Features

| Feature | Details |
|---|---|
| 🤖 **AI Classification** | LLM classifies complaints into 5 categories |
| 🔀 **Conditional Routing** | Routes to correct department via LangGraph edges |
| 🔁 **Retry Loop** | Asks follow-up questions for vague complaints |
| 🛠️ **3 Tools** | Department Directory, Status Lookup, Database |
| 🧩 **Memory** | MemorySaver with thread_id for session continuity |
| 📐 **Structured Output** | Pydantic models ensure reliable routing |
| 🖥️ **Streamlit UI** | Premium dark-themed 3-tab portal |
| 📊 **Status Tracking** | Real-time complaint tracking by ID |

---

## 🗺️ LangGraph Architecture

```
START
  ↓
receive_complaint
  ↓
analyze_complaint
  ↓ (conditional)
classify_complaint ◄──────────────────────────┐
  ↓ (conditional)                             │
Is Complaint Clear? ──No──► ask_more_info ────┘
  │ Yes
  ↓
route_to_department
  ↓
generate_complaint_id
  ↓
save_complaint
  ↓
track_complaint_status
  ↓
respond_to_citizen
  ↓
END
```

---

## 🎬 Demo Scenarios

### Scenario 1 — Water Supply
- **Input:** "My area has not received water supply for three days."
- **Output:** Category: Water Supply | Dept: WASA | Status: Received

### Scenario 2 — Pothole
- **Input:** "There is a huge pothole on Main Road causing traffic issues."
- **Output:** Category: Roads & Infrastructure | Dept: Road Maintenance | Status: Assigned for Review

### Scenario 3 — Vague Complaint (Loop)
- **Citizen:** "There is a problem."
- **Agent:** "Can you describe what type of problem and where it is located?"
- **Citizen:** "Street lights are not working in Sector G-8."
- **Agent:** Routes to Electricity Department ✅

---

## 🛠️ Tools

| Tool | Purpose |
|---|---|
| `department_directory_tool` | Maps category → department + contact + SLA |
| `complaint_status_lookup_tool` | Fetch complaint status by ID |
| `complaint_database_tool` | Save / update / retrieve complaints |

---

## 📐 State (TypedDict)

```python
class ComplaintState(TypedDict):
    complaint_text: str
    category: str
    department: str
    complaint_id: str
    status: str
    needs_more_info: bool
    citizen_name: str
    retry_count: int
    agent_response: str
    department_contact: str
    sla_days: int
    conversation_history: List
    error_message: str
```

---

## 🧩 Memory

Uses `MemorySaver` with `thread_id` — each citizen session is uniquely identified, enabling:
- Complaint history recall
- Conversation continuity
- Duplicate detection

---

*Built with ❤️ using LangGraph, LangChain, OpenAI GPT, Pydantic & Streamlit*
