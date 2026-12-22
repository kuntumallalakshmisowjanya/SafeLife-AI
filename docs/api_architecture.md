# SAFELIFE AI API Architecture

All routes are under `/api`. Admin endpoints require a valid Bearer JWT whose current
MongoDB user document has `role=admin` and `account_status=active`. The role is re-read
on protected requests, so changing a user's role or disabling the account takes effect
without relying on frontend state.

## API areas

```mermaid
flowchart LR
    FE[React pages and services] --> AUTH[/auth/*]
    FE --> EM[/emergency/*]
    FE --> CONTACTS[/contacts/*]
    FE --> MAPS[/hospitals/*]
    FE --> AGENTS[/agents/*]
    FE --> NOTIFY[/notifications/*]
    FE --> ADMIN[/admin/*]
    AUTH --> JWT[JWT + role/account checks]
    EM --> USER[User ownership checks]
    CONTACTS --> USER
    ADMIN --> RBAC[Admin-only dependency]
    JWT --> DB[(MongoDB)]
    USER --> DB
    RBAC --> DB
```

## Admin endpoints

| Method and path | Purpose |
|---|---|
| GET `/admin/dashboard/stats` | Actual database totals and today's counts |
| GET `/admin/users` | Search, registration-date filters and pagination |
| GET `/admin/users/{user_id}` | Safe profile, account status and emergency history |
| GET `/admin/users/{user_id}/login-history` | Login events for one account |
| GET `/admin/login-logs` | Filtered login events with pagination |
| GET `/admin/emergency-requests` | Filtered emergency reports with pagination |
| GET `/admin/emergency-analytics` | Category distribution and monthly trends |
| GET `/admin/registration-analytics` | Registration growth series |
| GET `/admin/login-analytics` | Daily successful logins and unique users |
| GET `/admin/export/users` | Authorized CSV export; excludes password hashes and tokens |
| PATCH `/admin/users/{user_id}/status` | Activate/deactivate and write admin audit log |

Date filters use ISO-8601 dates. Pagination validates `limit` and `offset`. Admin responses
never include password hashes, JWTs, provider secrets or unnecessary agent input data.
Unauthenticated requests receive 401; non-admin or inactive users receive 403.

## User registration and login

```mermaid
sequenceDiagram
    actor User
    participant FE as React
    participant API as FastAPI
    participant DB as MongoDB
    User->>FE: Register name/email/password
    FE->>API: POST /auth/register
    API->>API: Validate; hash password; force role=user
    API->>DB: Insert user with active status
    DB-->>API: Created user ID
    API-->>FE: Access token (never password hash)
    User->>FE: Login email/password
    FE->>API: POST /auth/login
    API->>DB: Read user; verify hash/status
    API->>DB: Insert one successful login_logs record
    API->>DB: Update last_login_at
    API-->>FE: Access token
```

## Admin authentication and data access

Admin users are provisioned only through the protected backend seed command or a controlled
database operator procedure. Login uses the same credentials endpoint; the UI then calls
`/auth/me` and only renders Admin routes for a current admin role. Every Admin API independently
enforces authorization. Hiding UI is not treated as an access control.
