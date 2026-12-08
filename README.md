
# ClaimGraph AI

### Evidence-Grounded Healthcare Claims Intelligence Platform

ClaimGraph AI is a full-stack healthcare claims intelligence platform that combines Knowledge Graphs, Retrieval-Augmented Generation (RAG), structured evidence verification, and Generative AI.

The platform helps insurance analysts investigate healthcare claims while providing patients with clear, plain-language explanations of their claim status.

**Project Status:** Portfolio-ready Minimum Viable Product (MVP), developed using synthetic healthcare claims and fictional insurance policies.

> **Disclaimer:** ClaimGraph AI is a demonstration platform. It does not process real patient information or make actual insurance coverage decisions.

---

## Key Features

### 1. Insurance Analyst Workspace

- Investigate healthcare claims using structured claim and policy data.
- Retrieve relevant insurance policies using vector similarity search.
- Validate policy applicability based on insurance plan, service date, and procedure.
- Identify missing, verified, and unverified claim evidence.
- Generate structured investigation reports.
- Produce evidence-grounded AI investigation explanations.
- Flag unresolved claims for human review.

### 2. Patient Explanation Workspace

- Search for a claim using its claim ID.
- View the current coverage-verification status.
- Receive a patient-friendly explanation in plain English.
- Understand which information is still missing.
- Review the next steps required for claim investigation.
- Access AI explanations checked for unsupported decisions and internal identifiers.

### 3. Knowledge Graph Intelligence

- Model relationships between claims, members, providers, procedures, insurance plans, and policies.
- Retrieve connected claim information using Neo4j.
- Explore relationships through the Knowledge Graph interface.
- Support claim investigations with graph-based context.

### 4. Policy Intelligence

- Store and retrieve fictional insurance policy documents.
- Generate embeddings for semantic policy retrieval.
- Search policy evidence using PostgreSQL and pgvector.
- Classify retrieved policies by relevance.
- Validate policy effective dates and applicability.
- Distinguish directly relevant policies from supporting or unverified evidence.

### 5. Evidence-Grounded Generative AI

- Generate analyst-focused explanations using Google Gemini.
- Generate separate patient-friendly explanations.
- Validate generated outputs before exposing them through API endpoints.
- Preserve structured coverage determinations.
- Prevent unsupported automated approval or denial statements.
- Require human review when available evidence is insufficient.

---

## Technology Stack

| Component | Technology |
|---|---|
| Frontend | React, Vite, JavaScript, CSS |
| Backend | Python, FastAPI |
| Knowledge Graph | Neo4j |
| Relational Database | PostgreSQL |
| Vector Database | pgvector |
| Embeddings | Sentence Transformers |
| Generative AI | Google Gemini |
| API Testing | FastAPI TestClient |
| Automated Testing | pytest |
| Containerisation | Docker |
| Development Environment | VS Code, Git |

---

## How ClaimGraph AI Works

The investigation pipeline follows an evidence-grounded workflow.

### Step 1: Claim Retrieval

The system retrieves claim information and associated relationships from the knowledge graph.

### Step 2: Policy Retrieval

Relevant insurance policy documents are retrieved using semantic vector search.

### Step 3: Policy Validation

Retrieved policies are evaluated against:

- Insurance plan applicability
- Policy effective date
- Procedure relevance

### Step 4: Claim Evidence Verification

The system examines available evidence relating to:

- Member eligibility
- Medical necessity
- Provider network participation
- Prior authorisation

Evidence is classified as VERIFIED, MISSING, or UNVERIFIED.

### Step 5: Evidence Sufficiency Assessment

The system evaluates whether enough verified information is available to support further investigation.

Missing information is identified without automatically treating the claim as denied.

### Step 6: Structured Investigation Report

The backend generates a structured JSON report containing policy findings, evidence verification results, coverage status, and human-review requirements.

### Step 7: AI Explanation Generation

Google Gemini generates two separate explanations:

**Analyst explanation:** Technical investigation findings, policy evidence, and verification results.

**Patient explanation:** Plain-language explanation of the claim's current status and outstanding information.

### Step 8: Output Validation

Generated explanations are checked against structured investigation results before being returned through their API endpoints.

### Step 9: Human Review

Claims with insufficient evidence remain unverified and require further investigation.

---

## Application Workspaces

### Claims Dashboard

The main workspace provides two interfaces.

**Analyst View**

Displays claim details, policy evidence, verification results, investigation findings, and AI-generated explanations.

**Patient View**

Displays claim status, missing verification information, next steps, and a simplified AI-generated explanation.

### Policy Intelligence

Provides an interface for exploring retrieved policy evidence and its relevance to a claim.

### Knowledge Graph

Provides visual exploration of connected claim information and relationships.

---

## Example Investigation

The following example uses fictional healthcare claims data.

**Claim ID:** `CLM-00434`

**Procedure:** Synthetic therapy session

**Insurance Plan:** Example Silver

**Coverage Determination:** `NOT_VERIFIED`

| Verification Element | Status |
|---|---|
| Member eligibility | MISSING |
| Medical necessity | MISSING |
| Provider network | MISSING |
| Prior authorisation | MISSING |
| Human review required | Yes |

### Interpretation

The investigation identified relevant policy evidence, but the claim-level verification information was incomplete.

The claim therefore remains NOT_VERIFIED.

**NOT_VERIFIED does not mean the claim has been denied.** It means coverage has not yet been confirmed using the available evidence.

A human reviewer must examine the outstanding information before a coverage decision can be confirmed.

---

## API Endpoints

ClaimGraph AI exposes REST API endpoints using FastAPI.

| Method | Endpoint | Description |
|---|---|---|
| GET | `/` | Application information |
| GET | `/health` | Backend health check |
| GET | `/claims/{claim_id}/investigation` | Run a claim investigation |
| GET | `/claims/{claim_id}/explanation` | Retrieve validated analyst explanation |
| GET | `/claims/{claim_id}/patient-explanation` | Retrieve validated patient explanation |
| GET | `/claims/{claim_id}/graph` | Retrieve claim knowledge graph |
| GET | `/claims/{claim_id}/evidence` | Retrieve claim evidence verification |

Interactive API documentation is available locally at:

`http://127.0.0.1:8000/docs`

---

## Local Development

### Prerequisites

- Python 3.10 or later
- Node.js and npm
- Docker Desktop
- Git
- A Google Gemini API key

### 1. Prepare the Python Environment

Open PowerShell in the project root.

```powershell
py -3.10 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
```

### 2. Start Database Services

Start the project's configured Neo4j and PostgreSQL services using Docker Compose.

```powershell
docker compose up -d
```

### 3. Configure Environment Variables

The backend requires the following configuration:

- `NEO4J_PASSWORD`
- `DATABASE_URL`
- `PGPASSWORD`
- `GEMINI_API_KEY`

Set the required credentials securely in the backend's runtime environment.

Do not commit API keys, passwords, or other secrets to GitHub.

### 4. Start the FastAPI Backend

From the project root:

```powershell
.\.venv\Scripts\python.exe -m uvicorn claimgraph.api:app --reload --host 127.0.0.1 --port 8000
```

Backend API documentation:

`http://127.0.0.1:8000/docs`

### 5. Start the React Frontend

Open another terminal.

```powershell
cd frontend
npm install
npm run dev
```

Open the local address displayed by Vite, typically:

`http://localhost:5173`

---

## Automated Testing

ClaimGraph AI includes automated tests covering investigation behaviour, API responses, evidence validation, and output safeguards.

Run the full Python test suite from the project root:

```powershell
.\.venv\Scripts\python.exe -m pytest tests -q
```

**Latest verified development result: 73 tests passed.**

### Frontend Production Build

```powershell
cd frontend
npm run build
```

The build generates production frontend assets in `frontend/dist`.

---

## Safety and Limitations

ClaimGraph AI is currently a portfolio demonstration using synthetic data.

- No real patient records are required.
- Insurance policies are fictional.
- The platform does not issue actual insurance coverage decisions.
- Missing evidence is not treated as automatic denial.
- Policy retrieval similarity is not a coverage-confidence score.
- Human review remains necessary for unresolved investigations.
- Authentication and production-grade access controls are not yet implemented.
- The application has not been validated for real-world healthcare operations.

---

## Future Improvements

Potential enhancements include:

- Role-based authentication and authorisation
- Investigation audit trails
- Additional synthetic healthcare claims scenarios
- Automated deployment pipelines
- Expanded retrieval evaluation
- Improved monitoring and observability
- More extensive patient explanation quality testing
- Secure deployment architecture

---

## Project Purpose

ClaimGraph AI demonstrates how knowledge graphs, semantic retrieval, structured evidence verification, and generative AI can be integrated into a healthcare claims intelligence workflow.

The project highlights practical applications of:

- Data engineering
- Knowledge graph modelling
- Retrieval-Augmented Generation
- Generative AI integration
- Backend API development
- Full-stack application development
- Automated testing
- Evidence-grounded decision support

---

**ClaimGraph AI — Knowledge Graph RAG for Healthcare Claims Intelligence**
