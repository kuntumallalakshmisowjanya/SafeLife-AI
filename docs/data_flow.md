# SAFELIFE AI Data Flows

## Request and trust boundaries

```mermaid
flowchart TD
    U[User browser] -->|HTTPS JSON; JWT where required| API[FastAPI]
    A[Admin browser] -->|HTTPS JSON; JWT| API
    API -->|application DB account, TLS| DB[(MongoDB Atlas)]
    API -->|server-side API key| GOOGLE[Google Maps / Places / Routes]
    API -->|server-side credentials| TWILIO[Twilio]
    BROWSERVOICE[Browser speech API] -->|recognized text with user action| U
    U -->|report and explicit location consent| API
    API --> GRAPH[LangGraph]
    GRAPH --> API
    API -->|sanitized result| U
```

MongoDB URIs and provider credentials never pass through the browser. The browser sends
coordinates only after user permission. Message preparation and location sharing require
user review and consent.

## Emergency data lifecycle

1. Validate category, description, language and optional coordinates.
2. Associate an authenticated `user_id` when the caller has a valid token.
3. Persist `location_consent`; only persist coordinates if true.
4. Execute the category-specific LangGraph path and store limited agent execution metadata.
5. Persist emergency history and actual notification provider outcomes.
6. Permit users to read only their own request data; an Admin API can read application-wide
   data after backend role authorization.
7. Keep direct 112 calling independent of all network workflows.

## Analytics definitions

- Registered users: count all user documents.
- Total logins: count successful login log records, not distinct users.
- Unique logged-in users: distinct `user_id` among successful login records.
- Today's counts: start/end boundaries in the configured application timezone, converted to
  UTC before MongoDB matching.
- Last login: most recent successful login record per user; the user document's
  `last_login_at` is maintained as a fast summary.

No sample counts are returned as production analytics. A missing database is an explicit
service-unavailable response.
