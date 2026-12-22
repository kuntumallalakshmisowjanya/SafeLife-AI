# SAFELIFE AI Emergency Workflow

## Emergency Execution Flow

```mermaid
flowchart TD
    A[User Reports Emergency] --> B[Emergency Detection Agent]
    B --> C[Situation Analysis Agent]
    C --> D[LangGraph Orchestrator]
    D --> E[Location Agent]
    E --> F{Identify Emergency Type}

    F -->|Medical| G[Hospital Finder Agent]
    F -->|Road Accident| H[Rescue Assistance]
    F -->|Women Safety| I[Women Safety Assistance]
    F -->|Elderly| J[Elderly Assistance]
    F -->|Other| K[Other Assistance]

    G --> L[Communication Agent]
    H --> L
    I --> L
    J --> L
    K --> L

    L --> M{User Approval Required}
    M -->|Approved| N[Send Configured Notification]
    M -->|Not Approved| O[Do Not Send]
    N --> P[Response Coordinator]
    O --> P
    P --> Q[Display Final Assistance]
    Q --> R[Store Execution Logs]
```

## Human Approval Checkpoint

No notification or location sharing occurs without explicit approval. The communication
agent generates a preview; the user may edit or cancel it before submission.

## Agent Responsibilities

| Agent | Purpose | Activated when |
|---|---|---|
| Emergency Detection | Classifies category and extracts facts | Every report |
| Situation Analysis | Assesses urgency and provides safe, non-diagnostic guidance | Every report |
| Location | Collects and validates permitted location data | Location is available or requested |
| Hospital Finder | Searches and verifies nearby place records | Medical emergencies |
| Communication | Prepares consent-based messages and notifications | Communication is relevant |
| Response Coordinator | Aggregates results and maintains final status | Every completed workflow |

## 112 Safety Rule

The frontend renders a direct `tel:112` call action on the homepage and emergency pages.
It must remain usable without login, voice recognition, AI availability or network access.
