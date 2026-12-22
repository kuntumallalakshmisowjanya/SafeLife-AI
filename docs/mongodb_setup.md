# MongoDB Setup

SAFELIFE AI uses MongoDB Atlas through Motor, the asynchronous PyMongo client.
The backend creates the required indexes on startup after confirming the connection.

## Atlas setup

1. Create a MongoDB Atlas project and cluster.
2. Create a database user with only the permissions needed by the application.
3. Configure Atlas Network Access for the backend host.
4. Copy the Atlas connection string and replace the username, password and database
   placeholder as needed.
5. Copy `backend/.env.example` to `backend/.env` and set:

```env
MONGODB_URI=mongodb+srv://<username>:<password>@<cluster-host>/
MONGODB_DATABASE=safelife_ai
```

Keep the real `.env` file private; it is excluded by `.gitignore`.

## Collections

The backend uses these collections:

- `users`
- `login_logs`
- `emergency_contacts`
- `emergency_requests`
- `emergency_history`
- `notifications`
- `agent_logs`
- `admin_audit_logs` (administrative security trail)

Collection document shapes are described in `backend/app/models/documents.py`.
Index definitions are in `backend/app/database/indexes.py`; JSON Schema validators are
in `backend/app/database/validators.py`. They are applied at backend startup. Login logs
expire after the configured `LOGIN_LOG_RETENTION_DAYS` (180 days by default); admin audit
records expire after `ADMIN_AUDIT_RETENTION_DAYS` (365 days by default). Existing records
are not deleted or rewritten by validation setup.

## Secure initial admin

There is no public admin registration endpoint. To provision an admin account:

1. Configure `MONGODB_URI`, `MONGODB_DATABASE`, `BOOTSTRAP_ADMIN_EMAIL`,
   `BOOTSTRAP_ADMIN_NAME` and a unique `BOOTSTRAP_ADMIN_PASSWORD` of at least 12
   characters in the backend-only `.env`.
2. From the backend folder, run:

```powershell
& ".\.venv\Scripts\python.exe" -m scripts.create_admin
```

The script creates or promotes only the exact configured account and stores a password
hash. Remove the bootstrap password from the environment after provisioning. Admin
credentials must never be added to React environment files or source control.

## Run the backend

```powershell
cd "C:\Users\Admin\Desktop\SAFELIFE AI\backend"
Copy-Item .env.example .env
# Add the Atlas URI and database name to .env before starting.
& ".\.venv\Scripts\python.exe" -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

`GET http://127.0.0.1:8000/health` reports whether MongoDB connected. When Atlas is not
configured, the API reports `not_configured`; authentication endpoints return an explicit
service-unavailable response rather than pretending data was saved.
