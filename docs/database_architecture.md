# SAFELIFE AI Database Architecture

## MongoDB collections and relationships

```mermaid
erDiagram
    USERS ||--o{ LOGIN_LOGS : authenticates
    USERS ||--o{ EMERGENCY_CONTACTS : owns
    USERS ||--o{ EMERGENCY_REQUESTS : submits
    USERS ||--o{ EMERGENCY_HISTORY : has
    USERS ||--o{ NOTIFICATIONS : receives
    EMERGENCY_REQUESTS ||--o{ EMERGENCY_HISTORY : summarizes
    EMERGENCY_REQUESTS ||--o{ NOTIFICATIONS : triggers
    EMERGENCY_REQUESTS ||--o{ AGENT_LOGS : records
    USERS ||--o{ ADMIN_AUDIT_LOGS : performs

    USERS {
      ObjectId _id
      string name
      string email UK
      string phone
      string password_hash
      string role
      string account_status
      datetime created_at
      datetime updated_at
      datetime last_login_at
    }
    LOGIN_LOGS {
      ObjectId _id
      ObjectId user_id
      datetime login_at
      string login_status
      string session_id
      string authentication_method
    }
    EMERGENCY_REQUESTS {
      ObjectId _id
      ObjectId user_id
      string emergency_type
      string description
      boolean location_consent
      object location
      string status
      datetime created_at
      datetime updated_at
    }
    EMERGENCY_CONTACTS {
      ObjectId _id
      ObjectId user_id
      string contact_name
      string phone_number
      string relationship
      datetime created_at
    }
    EMERGENCY_HISTORY {
      ObjectId _id
      ObjectId user_id
      ObjectId emergency_request_id
      string emergency_type
      string status
      datetime created_at
    }
    NOTIFICATIONS {
      ObjectId _id
      ObjectId user_id
      ObjectId emergency_request_id
      string notification_type
      string approval_status
      string delivery_status
      datetime created_at
    }
    AGENT_LOGS {
      ObjectId _id
      ObjectId emergency_request_id
      string agent_name
      string execution_status
      number execution_time
      datetime created_at
    }
    ADMIN_AUDIT_LOGS {
      ObjectId _id
      ObjectId admin_user_id
      string action
      string target_type
      string target_id
      datetime created_at
    }
```

## Index, validation and retention policy

- `users.email`: normalized, unique index.
- `login_logs`: `{login_status, login_at}`, `{user_id, login_at}` and TTL on `login_at`.
  Retention defaults to 180 days and is configurable.
- `emergency_requests`: `{user_id, created_at}`, `{emergency_type, created_at}`,
  `{status, created_at}` and unique `request_id`.
- `emergency_contacts`: `{user_id, created_at}`.
- `emergency_history`: `{user_id, created_at}` and unique `emergency_request_id`.
- `notifications`: `{user_id, created_at}` and `{emergency_request_id, created_at}`.
- `agent_logs`: `{emergency_request_id, created_at}`.
- `admin_audit_logs`: `{admin_user_id, created_at}` and TTL retention.
- MongoDB collection validators constrain core required fields and enum values. App-level
  Pydantic schemas validate requests before persistence.

Failed login records do not contain passwords, tokens, or raw request bodies. Agent logs hold
only safe summaries and execution metadata. Location is persisted only when consent is true.

## Access control

The React app connects to FastAPI only. Atlas credentials exist only in backend environment
variables. Use a least-privilege application database user; keep Atlas owner/operator
credentials separate from application-level ADMIN accounts.
