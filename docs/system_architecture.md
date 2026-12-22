# SAFELIFE AI System Architecture

## Platform boundary

The React/Vite client communicates only with the FastAPI service. MongoDB credentials,
Twilio credentials and server-side Google API credentials stay in backend environment
variables. Browser Maps keys, if required, must be separately restricted to approved
origins and APIs. User and Admin are application roles; Atlas operators use separate
database credentials and are not application admins.

```mermaid
flowchart TD
    U[User] --> WEB[React.js + Vite]
    A[Admin] --> WEB
    WEB --> AUTH[FastAPI AuthN/AuthZ + RBAC]
    AUTH --> API[FastAPI REST API]
    API --> EM[Emergency Service]
    EM --> LG[LangGraph Orchestrator]
    LG --> DET[Emergency Detection Agent]
    DET --> SIT[Situation Analysis Agent]
    SIT --> LOC[Location Agent]
    LOC --> ROUTE{Conditional Router}
    ROUTE -->|Medical| HOSP[Hospital Finder Agent]
    ROUTE -->|Road accident| RESCUE[Road Accident Workflow]
    ROUTE -->|Women safety| SAFE[Women Safety Workflow]
    ROUTE -->|Elderly| ELDER[Elderly Assistance Workflow]
    ROUTE -->|Other| OTHER[Other Emergency Workflow]
    HOSP --> MAPS[Google Maps / Places / Routes]
    RESCUE --> COM[Communication Agent]
    SAFE --> COM
    ELDER --> COM
    OTHER --> COM
    MAPS --> COM
    COM --> APPROVE[User consent / notification approval]
    APPROVE --> TWILIO[Twilio Notifications]
    APPROVE --> COORD[Response Coordinator]
    TWILIO --> COORD
    COORD --> API
    API --> DB[(MongoDB Atlas)]
    API --> VOICE[Voice services: browser speech / configured provider]
    API --> WEB
    DB --> ADMIN[Admin analytics / user management]
    ADMIN --> AUTH
```

The emergency workflow preserves direct 112 calling in the frontend. Calling does not
depend on login, backend availability, MongoDB, AI agents, location or notification services.

## Frontend architecture

- Pages: public home, login, registration, assistance modules, user dashboard and admin pages.
- Shared components: route navigation, emergency call action, status, tables and chart wrappers.
- Services/hooks: FastAPI client, auth token management, permission-based location and browser voice.
- Admin routes render only after the backend confirms the token's current role.
- No admin credentials, MongoDB connection string, or server-only API key ships to Vite.

## Backend architecture

- Authentication: password hashing, signed short-lived JWT, active-account check and role dependencies.
- API: Pydantic validation, request ownership enforcement, pagination and explicit provider failures.
- Domain services: emergency workflow, notification consent, map lookups and admin aggregation.
- Database: asynchronous MongoDB client, collection validators, indexes and retention configuration.
- Operations: environment configuration, health status, authentication event logging and audit records.

## Admin access sequence

```mermaid
sequenceDiagram
    actor Admin
    participant UI as Admin Login UI
    participant API as FastAPI Auth/RBAC
    participant DB as MongoDB Atlas
    Admin->>UI: Submit email and password
    UI->>API: POST /api/auth/login
    API->>DB: Verify password hash and account status
    DB-->>API: User document with role
    API->>DB: Record one successful login event
    API-->>UI: Signed access token
    UI->>API: GET /api/auth/me
    API->>DB: Re-read current role and status
    API-->>UI: Role=admin
    UI->>API: GET /api/admin/dashboard/stats
    API->>DB: Admin-only aggregation
    DB-->>API: Actual aggregate results
    API-->>UI: Validated stats
```

Admin bootstrap is an explicit backend CLI operation using environment-provided
credentials. Public registration always assigns `user`; there is no public admin signup.
