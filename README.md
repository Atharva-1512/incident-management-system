# Incident Management System (IMS)

A production-grade, SRE-focused incident management pipeline designed to monitor complex distributed stacks and mediate failure workflows. Built with **FastAPI**, **React**, and **Docker**.

## 🎯 Engineering Challenge Highlights

This system is built to ingest high-volume signals, process them reliably using backpressure and debouncing, and provide a streamlined UI for SREs to investigate and resolve issues with mandatory Root Cause Analysis (RCA). 

### Key Features Implemented:
*   **High-Throughput Ingestion:** Leverages FastAPI's async capabilities with a configured rate limiter (`100,000 requests/minute`) to handle massive bursts of traffic.
*   **Backpressure & Memory Management:** Protected by a bounded `asyncio.Queue` (capacity 10k). If the ingestion rate exceeds worker capacity, it safely rejects signals with `429 Too Many Requests` to prevent memory leaks and out-of-memory (OOM) crashes.
*   **Intelligent Debouncing:** Rapid signals (e.g., 100 signals per second) for the same component (like `CACHE_CLUSTER_01`) are grouped within a rolling 10-second window. This creates a single parent `WorkItem` to prevent alert fatigue while attaching all raw signals as forensic evidence.
*   **Mandatory RCA Enforcement:** Leveraging the **State Pattern**, incidents cannot be transitioned to `CLOSED` without a completed Root Cause Analysis.
*   **Automated MTTR:** Automatically calculates Mean Time To Repair (MTTR) as soon as an incident transitions to `RESOLVED`.
*   **Resilience:** Incorporates asynchronous DB transaction retries and graceful error handling in worker routines.

---

## 🏗 Architecture & Storage

```mermaid
graph TD
    Client[Monitored Services] -->|Signals| API[FastAPI Ingestion]
    API -->|100k/min Rate Limit| Queue[Bounded Async Queue]
    Queue -->|Backpressure / Metrics| API
    
    Queue --> Debouncer[Debouncing Layer - 10s Window]
    Debouncer --> Workers[Async Worker Fleet]
    
    Workers -->|Writes Raw Audit| RawStore[(Data Lake: Raw Signals)]
    Workers -->|ACID Transactions| SQLStore[(Source of Truth: SQLite)]
    Workers -->|Time-series| AggStore[(Aggregations)]
    Workers -->|Invalidates| Cache[In-Memory Cache]
    
    SQLStore --> Workflow[Workflow Engine: State & Strategy Patterns]
    Cache -->|Real-time Hot Path| UI[React Dashboard]
```

### Storage Separation (Data Handling Rubric)
1.  **The Data Lake (Raw Store):** Retains high-volume, unstructured signal payloads for auditing and deep investigation.
2.  **The Source of Truth (WorkItem Store):** An ACID-compliant SQL database tracking structured Work Items and RCA records transactionally.
3.  **The Hot-Path Cache:** Maintains real-time dashboard states in-memory, avoiding expensive DB queries on every UI refresh. Automatically invalidated upon incident updates.
4.  **Aggregations:** Tracks time-series data and component failure counts.

---

## 🧩 Design Patterns

1.  **State Pattern (Workflow Engine):** Work item transitions are explicitly handled by state classes (`OpenState`, `InvestigatingState`, `ResolvedState`, `ClosedState`). This encapsulates transition logic, automates MTTR calculation on resolve, and enforces mandatory RCA validation on close.
2.  **Strategy Pattern (Alerting):** Different severity levels (`P0`, `P1`, `P2`) execute entirely different alert strategies, making it trivially easy to extend (e.g., adding PagerDuty for P0 vs. Email for P2).

---

## 💻 Tech Stack Choices

*   **Backend:** Python 3.11, FastAPI, Uvicorn, SQLAlchemy, aiosqlite, slowapi. Chosen for native `asyncio` concurrency, minimal overhead, and high-throughput REST semantics.
*   **Frontend:** React 18, Axios, React Router. Uses a modern, custom CSS variable-driven dark theme for a premium SRE dashboard feel.
*   **Infrastructure:** Docker & Docker Compose for immediate, reliable local deployment and horizontal scaling simulation.

---

## 🚀 How to Run Locally

### 1. Start the Environment
Ensure Docker and Docker Compose are installed.
```bash
docker-compose up --build
```

### 2. Access the System
*   **Dashboard (UI):** [http://localhost:3000](http://localhost:3000)
*   **API Documentation:** [http://localhost:8000/docs](http://localhost:8000/docs)
*   **Health & Metrics:** [http://localhost:8000/health](http://localhost:8000/health)

### 3. Simulate Traffic (Load Testing)
Open a separate terminal to generate mock failures. The backend queue and UI will dynamically respond.

**Random Background Noise:**
```bash
python scripts/signal_generator.py random 50
```

**Massive Failure Burst (Backpressure test):**
```bash
python scripts/signal_generator.py burst db_outage
# Or try: cache_failure, api_degradation
```

---

## 📡 API Endpoints Overview

*   `POST /signals` - Ingest signals (Rate-limited, Queued)
*   `GET /work-items` - Live Dashboard Feed (Served from Cache)
*   `GET /work-items/{id}` - Deep dive into an incident & its raw signals
*   `PUT /work-items/{id}` - Transition state and submit RCA
*   `GET /health` - Observability: Queue size, throughput, active incidents
*   `GET /metrics` - Raw prometheus-style throughput counters
