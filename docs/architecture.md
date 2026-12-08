
# ClaimGraph AI — System Architecture

```mermaid
flowchart TD
    A["React + Vite Frontend"] --> B["FastAPI REST API"]

    B --> C["Claim Investigation Orchestrator"]

    C --> D["Neo4j Knowledge Graph"]
    C --> E["PostgreSQL + pgvector"]

    D --> F["Claim and Relationship Context"]
    E --> G["Policy Evidence Retrieval"]

    F --> H["Evidence Verification"]
    G --> I["Policy Applicability Validation"]

    H --> J["Evidence Sufficiency Assessment"]
    I --> J

    J --> K["Structured Investigation Report"]

    K --> L["Google Gemini"]

    L --> M["Analyst Explanation"]
    L --> N["Patient Explanation"]

    M --> O["Analyst Output Validator"]
    N --> P["Patient Output Validator"]

    O --> Q["Analyst View"]
    P --> R["Patient View"]

    Q --> A
    R --> A
```

## Architecture Overview

ClaimGraph AI uses a React frontend and a FastAPI backend to investigate synthetic healthcare claims.

Neo4j provides graph-based claim relationships, while PostgreSQL and pgvector support policy evidence retrieval.

Structured validation and evidence sufficiency checks produce an investigation report. Google Gemini generates separate analyst and patient explanations, which are validated before being returned through the API.

The system does not automatically approve or deny claims. Unresolved coverage determinations require human review.
