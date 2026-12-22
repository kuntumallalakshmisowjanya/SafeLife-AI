# SAFELIFE AI Architecture

## System Overview

SAFELIFE AI is a full-stack, agentic emergency assistance platform. The React frontend
collects emergency requests and location or voice input, while FastAPI validates the
request, authenticates users and executes category-specific workflows.

The 112 calling option is implemented in the frontend and is independent of authentication,
backend availability and LangGraph execution.

## Component Architecture

```mermaid
flowchart TD
    U[User] --> FE[React + Vite Frontend]
    FE --> AUTH[JWT Authentication]
    FE --> API[FastAPI REST API]
    FE --> CALL[Direct 112 Calling]

    AUTH --> DB[(MongoDB Atlas)]
    API --> VALID[Request Validation]
    VALID --> ER[Emergency Management Service]
    ER --> LG[LangGraph Orchestrator]

    LG --> ED[Emergency Detection Agent]
    ED --> SA[Situation Analysis Agent]
    SA --> LA[Location Agent]
    LA --> ROUTE{Conditional Routing}

    ROUTE -->|Medical| HF[Hospital Finder Agent]
    ROUTE -->|Road Accident| RA[Rescue and Medical Workflow]
    ROUTE -->|Women Safety| WS[Women Safety Workflow]
    ROUTE -->|Elderly| EA[Elderly Assistance Workflow]
    ROUTE -->|Other| OA[Other Emergency Workflow]

    HF --> MAP[Google Maps, Places and Routes APIs]
    RA --> COM[Communication Agent]
    WS --> COM
    EA --> COM
    OA --> COM
    MAP --> COM

    COM --> APPROVAL{User Approval}
    APPROVAL -->|Approved| NOTIFY[Configured Notification Provider]
    APPROVAL -->|Not Approved| RC[Response Coordinator]
    NOTIFY --> RC
    RC --> DB
    RC --> API
    API --> FE
    DB --> HISTORY[Emergency History and Agent Logs]
```

## Backend Modules

- `core/`: configuration, security and application-level exceptions
- `database/`: MongoDB connection, collection schemas and indexes
- `models/`: database document models
- `schemas/`: Pydantic request and response models
- `routes/`: authentication, emergency, agent, hospital and contact endpoints
- `agents/`: specialized agent implementations
- `graph/`: LangGraph shared state and conditional workflow
- `services/`: maps, notifications, location and voice integrations
- `middleware/`: rate limiting and security middleware

## Frontend Modules

- `components/`: reusable UI and emergency workflow components
- `pages/`: route-level pages
- `layouts/`: public and authenticated layouts
- `services/`: API and browser integration clients
- `hooks/`: location, voice and reusable state hooks
- `context/`: authentication and application state
- `routes/`: route declarations and protected routes
- `utils/`: shared constants and formatting helpers

## Request Flow

1. The frontend validates and submits an emergency report.
2. FastAPI validates and authenticates the request when it is not public assistance.
3. The emergency management service creates the request record.
4. LangGraph executes detection and situation analysis.
5. The location agent validates coordinates or manual location text.
6. Conditional routing executes only relevant category workflows.
7. Notification actions require explicit user approval.
8. The response coordinator combines results and writes execution logs.
9. The frontend displays status and assistance without claiming unsupported success.

## Reliability Rules

- Official emergency calling is always a direct frontend action.
- The backend never blocks or replaces the 112 calling option.
- Failed optional integrations return a real error state.
- Demo data is displayed only when no real API credentials are available and is clearly labelled.
- Locations are stored only after permission.
- Notifications are sent only after review and approval.
