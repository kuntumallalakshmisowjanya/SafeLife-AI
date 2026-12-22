# SAFELIFE AI API Documentation

Base URL: `/api`

## Authentication

| Method | Path | Access |
|---|---|---|
| POST | `/auth/register` | Public |
| POST | `/auth/login` | Public |
| GET | `/auth/me` | Bearer token |

## Emergency

| Method | Path | Access |
|---|---|---|
| POST | `/emergency/report` | Optional bearer token |
| GET | `/emergency/history` | Bearer token |
| GET | `/emergency/{request_id}` | Bearer token or authorized anonymous ownership |

## Agents

| Method | Path | Access |
|---|---|---|
| POST | `/agents/execute` | Bearer token |
| GET | `/agents/status` | Bearer token |

## Hospitals

| Method | Path | Access |
|---|---|---|
| GET | `/hospitals/nearby` | Bearer token or public emergency use |
| GET | `/hospitals/{place_id}` | Bearer token or public emergency use |
| GET | `/hospitals/directions` | Bearer token or public emergency use |

## Contacts

| Method | Path | Access |
|---|---|---|
| POST | `/contacts` | Bearer token |
| GET | `/contacts` | Bearer token |
| PUT | `/contacts/{contact_id}` | Bearer token |
| DELETE | `/contacts/{contact_id}` | Bearer token |

## Notifications

| Method | Path | Access |
|---|---|---|
| POST | `/notifications/prepare` | Bearer token |
| POST | `/notifications/send` | Bearer token and explicit approval |
| GET | `/notifications/status/{notification_id}` | Bearer token |

## Error Format

```json
{
  "detail": "Human-readable safe error",
  "code": "VALIDATION_ERROR"
}
```

The API uses standard HTTP status codes and does not expose secrets or internal provider errors.
