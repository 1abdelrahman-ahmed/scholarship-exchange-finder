# Scholarship Finder 🎓

An AI-powered, transparent academic scholarship and international exchange discovery platform built with **FastAPI**, **Vanilla HTML/CSS/JavaScript**, and the **Groq API**.

## Prototype in Action

![Scholarship Finder assistant showing matched scholarships and official sources](frontend/assets/assistant-scholarship-matches.png)

The assistant matches a student profile to scholarship opportunities and links to their official portals.

### What This Prototype Does Not Do

- It does not predict admission outcomes or guarantee eligibility; match status only reflects the listed program criteria.
- It does not submit applications or contact programs on your behalf; apply through official portals.
- It does not guess missing requirements, and illustrative records are not real active opportunities.

---

## 🌟 Human-AI Interaction (HAI) Principle: Transparency

University students seeking international scholarships often face black-box recommendations, vague requirements, and hallucinations from AI chatbots. **Scholarship Finder** addresses this challenge through complete, uncompromising transparency:

- **Rule-Based Deterministic Matching:** Eligibility criteria (target degree, nationality, academic stage, reported work experience, field of study, GPA threshold, English language, and age) are computed by a deterministic Python engine. The LLM is **never** permitted to guess or hallucinate eligibility status.
- **Three-Tier Status System:**
  - 🟢 **Eligible:** All mandatory criteria are confirmed and met.
  - 🟡 **Potentially Eligible:** Some mandatory information is unverified or missing from the student's profile (e.g., GPA or English score not yet provided).
  - 🔴 **Not Eligible:** At least one confirmed requirement is not satisfied (e.g., GPA below threshold or restricted nationality).
- **Comprehensive Criteria Breakdown:** Every opportunity features an inspectable evaluation table showing user values vs. requirements across all criteria.
- **Deterministic Reply Verification:** Chat replies are checked for unsupported factual claims, including numeric requirements and URLs.
- **Groq Fallback:** Replies containing claims the verifier cannot ground are replaced with the deterministic assessment from the matching engine.
- **Official Source Verification:** Every real scholarship links directly to the official government or university portal with the last verified date.
- **Demo vs. Official Data Transparency:** Synthetic records created for edge-case testing are prominently labeled as illustrative demo data.

---

## 🚀 Key Features

1. **Welcome Screen & Transparency Hub:**
   - Orientation for students explaining what the AI assistant can and cannot do.
   - Tailored scenarios for Egyptian master's applicants, summer research exchange students, and incomplete profiles.
2. **Student Profile Management:**
   - Complete personal, academic, English language (IELTS/TOEFL/Duolingo), and preference fields.
   - Dynamic GPA scale validation (4.0, 5.0, 10.0, 100 percentage scales).
   - Profile completeness indicator and missing field reminders.
   - Stored in browser `localStorage` (no database or account required).
   - Convenient "Load Sample Profile" button for instant testing.
3. **Opportunities Explorer:**
   - Evaluates the 14 curated scholarships and exchanges against the student's saved profile.
   - Real-time search and filter by country, funding type, and degree level.
   - Interactive **Transparency Breakdown Modal** with criteria-by-criteria analysis.
4. **AI Assistant Chatbot:**
   - Conversational assistant powered by the Groq API (`GROQ_MODEL`, set to `llama-3.3-70b-versatile` in `.env.example`).
   - Automatically injects profile context and authoritative matching engine evaluations.
   - One-click suggested prompts and fresh session management.
   - Graceful fallback: If no Groq API key is configured, the assistant automatically operates in deterministic engine mode without failing!

---

## 🛠️ Technology Stack

- **Frontend:**
  - Semantic HTML5, Modern CSS3 (CSS Grid & Flexbox, Plus Jakarta Sans typography, navy/subtle blue palette).
  - Vanilla JavaScript (ES6+, Fetch API, localStorage). No React/Vue/Angular required.
- **Backend:**
  - Python 3.10+
  - FastAPI
  - Pydantic v2
  - Uvicorn
- **AI Engine:**
  - Groq Python SDK (`groq`)
  - Model selected by `GROQ_MODEL` (`llama-3.3-70b-versatile` in the provided environment example)
- **Data Storage:**
  - `backend/data/scholarships.json` as single source of truth.
  - Browser `localStorage` for student profile.
  - In-memory session context for chat history.

---

## 📁 Project Structure

```
scholarship-exchange-finder/
│
├── backend/
│   ├── main.py                     # FastAPI application & route definitions
│   ├── requirements.txt            # Python dependencies
│   ├── .env.example                # Example environment variable file
│   │
│   ├── data/
│   │   └── scholarships.json       # Curated scholarship dataset (official + illustrative)
│   │
│   ├── services/
│   │   ├── matching.py             # Deterministic Python eligibility engine
│   │   └── chatbot.py              # Groq AI conversational service & fallback handler
│   │
│   └── models/
│       └── schemas.py              # Pydantic schemas for requests, responses & profiles
│
├── frontend/
│   ├── index.html                  # Dashboard SPA structure (Welcome, Profile, Assistant, Explorer)
│   ├── style.css                   # Custom SaaS styling, animations & responsive media queries
│   ├── app.js                      # Application logic, Fetch calls, validation & modal management
│   └── assets/                     # Icons and static resources
│
├── tests/
│   ├── test_matching.py            # Unit tests for matching rules, GPA normalization, edge cases
│   └── test_api.py                 # Integration tests for FastAPI endpoints & static file serving
│
├── .gitignore                      # Git ignore patterns (.env, venv, cache)
├── main.py                         # Root entry point forwarding to backend.main
├── Diagrams.md                     # HCAI system architecture and conversation flow diagrams
└── README.md                       # Documentation
```

---

## ⚙️ Installation & Setup

### 1. Prerequisites
- **Python 3.10+** (Python 3.12 or 3.13 recommended)
- `git`

### 2. Clone Repository & Open Directory
```bash
git clone https://github.com/1abdelrahman-ahmed/scholarship-exchange-finder
cd scholarship-exchange-finder
```

### 3. Create & Activate Virtual Environment

**Windows (PowerShell):**
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

**macOS / Linux:**
```bash
python3 -m venv venv
source venv/bin/activate
```

### 4. Install Dependencies
```bash
pip install -r backend/requirements.txt
```

### 5. Configure Environment Variables
Copy `.env.example` to `.env`:
```bash
cp backend/.env.example .env
```
Or on Windows PowerShell:
```powershell
Copy-Item backend\.env.example .env
```

Edit `.env` and insert your Groq API key:
```ini
GROQ_API_KEY=gsk_your_actual_groq_api_key_here
GROQ_MODEL=llama-3.3-70b-versatile
```

`GROQ_API_KEY` is obtained from [Groq Console](https://console.groq.com/keys) and belongs in the root `.env` file. It enables Groq-powered chat; the app, scholarship explorer, and deterministic matching work without it. If the key is missing or remains a placeholder, chat uses the deterministic fallback.

---

## 🏃 Running the Application

Start the local server using Uvicorn:

```bash
uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
```
or simply:
```bash
python main.py
```

Open your browser and navigate to:
👉 **`http://127.0.0.1:8000`**

The frontend is served directly by FastAPI as a unified single-origin application.

---

## 🧪 Running Automated Tests

Run the backend test suite:
```bash
pytest tests/ -v
```

This verifies:
- Health and status endpoints
- Scholarship dataset loading (both official and illustrative records)
- GPA normalization across scales (4.0, 5.0, 10.0, 100)
- Eligibility matching with complete profile
- Handling of missing GPA and detection of unmet GPA
- Handling of missing English language tests
- Funding preference rankings
- Static frontend file serving

---

## 📡 API Reference

### 1. Health Check
`GET /api/health`
- **Response:** Application status, Groq connection state, model name, and total dataset count.

### 2. Retrieve Scholarships
`GET /api/scholarships`
- **Response:** Full JSON list of curated scholarships and metadata.

### 3. Match Opportunities
`POST /api/match`
- **Request Body:**
  ```json
  {
    "profile": {
      "nationality": "Egyptian",
      "academic_status": "Graduated",
      "target_degree": "Master's",
      "field_of_study": "Computer Science",
      "gpa": 3.6,
      "gpa_scale": 4.0,
      "has_english_test": true,
      "english_test_type": "IELTS",
      "english_test_score": 7.0,
      "preferred_countries": ["Germany"]
    },
    "country_filter": "Germany",
    "funding_filter": "Fully Funded"
  }
  ```
- **Response:** Evaluated list with `eligibility_status`, `criteria_breakdown`, `matching_criteria`, `unmet_criteria`, `missing_information`, and deterministic `preference_score`.

### 4. Conversational Chat
`POST /api/chat`
- **Request Body:**
  ```json
  {
    "message": "Find fully funded master's scholarships in Germany.",
    "profile": { ... },
    "history": []
  }
  ```
- **Response:** `assistant_message`, `relevant_scholarships`, `sources`, and `missing_profile_fields`.

---

## ➕ How to Add New Scholarships to the Dataset

Open `backend/data/scholarships.json` and append a new record following this schema:

```json
{
  "id": "SCH015",
  "name": "Scholarship Name",
  "university": "University or Host Organization",
  "country": "Country",
  "description": "Clear description of the opportunity.",
  "degree_levels": ["Master"],
  "fields": ["Computer Science", "Engineering"],
  "eligibility": {
    "nationalities": ["Egyptian", "All"],
    "academic_status": ["Graduated", "Final Year"],
    "min_gpa": 3.0,
    "gpa_scale": 4.0,
    "max_age": null
  },
  "funding": {
    "type": "Fully Funded",
    "tuition": true,
    "monthly_stipend": true,
    "stipend_amount": "1,000 EUR/month",
    "accommodation": true,
    "travel": true
  },
  "language": {
    "ielts_required": true,
    "ielts_min_score": 6.5,
    "toefl_min_score": 85
  },
  "application": {
    "deadline": "November 1 annually",
    "application_url": "https://example.org/apply",
    "official_url": "https://example.org"
  },
  "transparency": {
    "source_url": "https://example.org",
    "last_verified": "2024-11-20",
    "data_status": "official"
  }
}
```

> ⚠️ **Important Data Integrity Rules:**
> - For real opportunities, use `data_status: "official"` and always provide verified official URLs.
> - For synthetic testing opportunities, use `data_status: "illustrative"` and prefix the name with `[DEMO / Illustrative]`.
> - Use `null` for unknown or unverified fields; never invent false requirements.

---

## 📄 License
Educational Demonstration Project developed for Human-AI Interaction (HCAI).
