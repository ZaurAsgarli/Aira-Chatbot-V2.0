# Aira ChatBot v2.0

Aira ChatBot v2.0 is an advanced, production-grade conversational AI pipeline originally designed as the core intelligent engine for the **Mynera** ecosystem. This upgraded iteration transitions the platform from a conversational prototype into an enterprise-ready system featuring a deterministic **Finite State Machine (FSM)** controller, multi-intent classification, real-time web grounding, dynamic career knowledge ingestion, and context-aware LLM orchestration.

---

## 📌 Project Architecture & Lifecycle Notice

* **v1.0 (Baseline Prototype):** Containerized foundational proof-of-concept for dialog orchestration.
* **v2.0 (Current Repository):** High-performance architecture integrating stateful dialog management, live web retrieval, structured question trees, and admin analytics.
* **v3.0 (Discontinued):** Future production releases were suspended following the operational halt of the parent **Mynera** project. This repository represents the final and most complete milestone of the engine.

---

## ✨ Key Features & Capabilities

* **Stateful FSM Controller:** Implements deterministic conversation state machines (`fsm_controller.py`) ensuring structured user progression and controlled fallbacks.
* **Orchestrated Multi-Model Pipeline:** Centralized AI orchestration (`ai_orchestrator.py`) managing context analysis, prompt tuning, and structured JSON output formatting.
* **Domain Knowledge Ingestion:** Automated indexing and processing pipelines for specialized domain data (e.g., career paths and requirement mapping via `ingest_careers.py`).
* **Web Search Grounding:** Dynamic retrieval augmentation (`web_search_service.py`) for live context verification and up-to-date query resolution.
* **Production-Grade API:** Built on **FastAPI** with structured validation schemas, admin routes, and monitoring middleware.

---

## 🛠 Tech Stack

* **Core Backend:** Python 3.10+, FastAPI, Uvicorn
* **Orchestration & State Logic:** Custom Finite State Machine (FSM), Context Analyzers
* **AI & Retrieval:** LLM Integration Layer, Web Search Augmentation
* **Data Management:** SQLite / PostgreSQL (via SQLAlchemy abstraction), JSON-based domain storage
* **Deployment & Testing:** Heroku-ready (`Procfile`), Docker, Pytest / Integration Verification Suites

---

## ⚙️ Getting Started

### Prerequisites

* Python 3.10 or higher
* Git

### Installation & Setup

1. **Clone the repository:**
   ```bash
   git clone [https://github.com/ZaurAsgarli/Aira-Chatbot-V2.0.git](https://github.com/ZaurAsgarli/Aira-Chatbot-V2.0.git)
   cd Aira-Chatbot-V2.0
   ```

2. **Create and activate a virtual environment:**
   ```bash
   python -m venv venv
   # Windows:
   .\venv\Scripts\activate
   # Linux/macOS:
   source venv/bin/activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure environment variables:**
   ```bash
   cp .env.example .env
   ```
   *Edit `.env` to supply your respective model keys and database connection configurations.*

5. **Run Database & Domain Ingestion:**
   ```bash
   python scripts/ingest_careers.py
   python scripts/verify_system.py
   ```

6. **Start the application:**
   ```bash
   python run.py
   ```
   The interactive API documentation will be available at `http://localhost:8000/docs`.

---

## 📌 Repository Structure

```text
Aira-Chatbot-V2.0/
├── config/                  # Persona and conversational settings
├── data/                    # Domain JSON datasets (careers, etc.)
├── scripts/                 # CLI chat client, migration, and verification tools
│   ├── chat_cli.py
│   ├── ingest_careers.py
│   └── verify_system.py
├── src/
│   ├── api/                 # FastAPI routes, schemas, and middleware
│   ├── database/            # Models, session managers, and migrations
│   ├── prompts/             # Intent classifiers, prompt builders, question trees
│   ├── services/            # FSM controller, LLM orchestrator, web search
│   ├── utils/               # Performance monitors and diagnostic helpers
│   ├── config.py
│   └── main.py
├── tests/                   # Integration and functional test suites
├── .env.example             # Configuration templates
├── Procfile                 # Deployment process file
├── requirements.txt         # Project dependencies
└── run.py                   # Application entrypoint
```

---

## 📄 License & Archival Notice

This repository represents an archived milestone developed under the Mynera project initiative and is preserved for technical showcase and academic evaluation.