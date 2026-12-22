# SAFELIFE AI Database Design

## MongoDB Collections

### users

- `_id`: ObjectId
- `name`: string
- `email`: normalized, unique string
- `password_hash`: bcrypt or Argon2 hash
- `role`: `user` or `admin`
- `profile`: optional nested profile fields
- `created_at`, `updated_at`: UTC timestamps

Unique index: `{ email: 1 }`

### emergency_contacts

- `user_id`: ObjectId
- `name`: string
- `phone`: string
- `relationship`: string
- `is_primary`: boolean
- `created_at`, `updated_at`: UTC timestamps

Index: `{ user_id: 1, is_primary: -1 }`

### emergency_requests

- `user_id`: optional ObjectId
- `category`: medical, road_accident, women_safety, elderly, other
- `description`: string
- `urgency`: string
- `location`: optional GeoJSON point and consent metadata
- `status`: enum
- `agent_results`: structured object
- `created_at`, `updated_at`: UTC timestamps

Indexes: `{ user_id: 1, created_at: -1 }`, `{ location: "2dsphere" }`

### emergency_history

- `request_id`: ObjectId
- `user_id`: optional ObjectId
- `summary`: string
- `final_status`: enum
- `created_at`: UTC timestamp

### notifications

- `request_id`: ObjectId
- `provider`: string
- `recipient`: masked or internally normalized identifier
- `status`: prepared, approved, queued, sent, delivered, failed
- `provider_reference`: optional provider ID
- `created_at`, `updated_at`: UTC timestamps

### agent_logs

- `request_id`: ObjectId
- `agent_name`: string
- `status`: running, succeeded, failed, skipped
- `started_at`, `completed_at`: UTC timestamps
- `input_summary`: safe structured summary
- `output_summary`: safe structured summary
- `error`: optional sanitized error

## Location Privacy

Location values are stored only when the user grants consent and the request explicitly
requires location-based assistance. Manual location text is stored as an optional text field
unless geocoding has been approved and succeeds.
