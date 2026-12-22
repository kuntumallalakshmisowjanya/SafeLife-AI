# SAFELIFE AI Agent Architecture

## Collaboration and conditional routing

```mermaid
flowchart TD
    R[Emergency report] --> DET[1. Emergency Detection Agent]
    DET --> SIT[2. Situation Analysis Agent]
    SIT --> LOC[3. Location Agent]
    LOC --> ROUTER{Category router}
    ROUTER -->|Medical| HOSP[4. Hospital Finder Agent]
    ROUTER -->|Road accident| RESCUE[Road Accident Workflow]
    ROUTER -->|Women safety| WOMEN[Women Safety Workflow]
    ROUTER -->|Elderly| ELDER[Elderly Assistance Workflow]
    ROUTER -->|Other| OTHER[Other Emergency Workflow]
    HOSP --> MAPS[Google Places / Routes]
    RESCUE --> COM[5. Communication Agent]
    WOMEN --> COM
    ELDER --> COM
    OTHER --> COM
    MAPS --> COM
    COM --> CONSENT{Explicit user approval?}
    CONSENT -->|Yes| TWILIO[Configured Twilio provider]
    CONSENT -->|No| SKIP[Do not send]
    TWILIO --> COORD[6. Response Coordinator]
    SKIP --> COORD
    COORD --> RESULT[Response and execution log]
```

## Agent contracts

| Agent | Input / output | Guardrails |
|---|---|---|
| Emergency Detection | User report to structured category and extracted facts | Does not infer unreported details |
| Situation Analysis | Report and category to urgency and safe guidance | No diagnosis; never delays 112 access |
| Location | User-permitted coordinates/manual location to validated location state | No location collection or sharing without consent |
| Hospital Finder | Medical category and permitted coordinates to provider place results | Never fabricates details; provider errors are visible |
| Communication | Reviewed request details to a message preview and provider status | Explicit approval required before send |
| Response Coordinator | Agent outputs to final response and execution status | Preserves partial failures and actual delivery outcomes |

Road accident, women safety, elderly and other emergency routes execute their category
workflow and only the shared communication and response components needed for the request.
The LangGraph state should retain request ID, category, consent flags, selected agents,
provider results, errors and timestamps. Do not put credentials or full secrets in agent logs.

## Emergency request workflow

```mermaid
sequenceDiagram
    actor User
    participant FE as React Frontend
    participant API as FastAPI
    participant Graph as LangGraph
    participant Places as Google Places/Routes
    participant Notify as Twilio
    participant DB as MongoDB
    User->>FE: Describe emergency; optional location consent
    FE->>API: POST /api/emergency/report
    API->>DB: Persist request and consent-scoped location
    API->>Graph: Execute shared state
    Graph->>Graph: Detect, analyze, validate location, route
    opt Medical assistance
        Graph->>Places: Search verified nearby places
        Places-->>Graph: Real provider response or failure
    end
    Graph-->>FE: Guidance and proposed assistance
    User->>FE: Review and approve notification, if desired
    opt Explicit approval and provider configured
        FE->>API: Send approved message
        API->>Notify: Submit message
        Notify-->>API: Actual provider status
        API->>DB: Persist notification result
    end
    Graph-->>API: Response and agent outcomes
    API->>DB: Persist history and sanitized logs
    API-->>FE: Final actual status
```
