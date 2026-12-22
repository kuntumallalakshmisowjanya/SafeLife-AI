# SAFELIFE AI

**Intelligence That Cares, Technology That Saves.**

SAFELIFE AI is a full-stack emergency assistance platform for medical emergencies,
road accidents, women safety, elderly assistance and other critical situations.

## Current Implementation

The workspace includes the React application, FastAPI APIs, LangGraph emergency workflow,
MongoDB collection validation/index setup, login event recording, role-protected Admin
pages and MongoDB aggregation endpoints. The direct 112 call remains independent of login
and AI processing. A live Atlas connection and real production analytics require the
operator to configure backend-only Atlas credentials; no sample counts or users are shown.

## Planned Structure

```text
SAFELIFE-AI/
├── frontend/
├── backend/
├── docs/
└── README.md
```

## Development Phases

1. Architecture and documentation
2. Frontend and backend scaffolding
3. React frontend
4. FastAPI backend
5. MongoDB Atlas
6. Google Maps integrations
7. LangGraph agents
8. Emergency workflows
9. Telugu and English voice interaction
10. Emergency contacts and notifications
11. Authentication and security
12. Testing and deployment

## Required Accounts and Configuration

- MongoDB Atlas cluster and database credentials
- Google Maps, Places and Routes API project
- Optional Twilio account and verified phone configuration
- Optional production AI model credentials for LangGraph

No secrets should be committed to source control.

## Local Setup

### Backend

```powershell
cd "C:\Users\Admin\Desktop\SAFELIFE AI\backend"
& ".\.venv\Scripts\python.exe" -m pip install -r requirements.txt
Copy-Item .env.example .env
& ".\.venv\Scripts\python.exe" -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Backend health: `http://127.0.0.1:8000/health`

### Frontend

Node.js is installed locally. Open a fresh terminal if `node` or `npm` is not in PATH:

```powershell
cd "C:\Users\Admin\Desktop\SAFELIFE AI\frontend"
$env:PATH="C:\Program Files\nodejs;" + $env:PATH
npm.cmd install
Copy-Item .env.example .env
npm.cmd run dev -- --host 127.0.0.1
```

Frontend: `http://127.0.0.1:5173`

## External Configuration

1. Create a MongoDB Atlas cluster, create a database user and copy the connection URI into `backend/.env`.
2. Create a Google Cloud project with billing enabled and enable the Places API used by the
   backend's Nearby Search and Place Details requests.
3. Enable **Places API (New)** with billing enabled, create a server key restricted to
   Places API (New), and set it as `GOOGLE_PLACES_API_KEY` in `backend/.env`. For a deployed backend, also restrict the key
   to the server's IP address. Keep this key out of frontend files and browser requests.
4. `VITE_GOOGLE_MAPS_API_KEY` is only needed if you later add a browser-rendered map; it is
   not needed for the current hospital search or Google Maps links.
5. Optionally create a Twilio account and set `TWILIO_ACCOUNT_SID`, `TWILIO_AUTH_TOKEN` and `TWILIO_FROM_NUMBER`.
6. Never commit `.env` or real secret values.
7. Login and registration routes have app-level IP rate limits. For multi-instance
   production deployments, also configure a shared/API-gateway rate limit.

### AI emergency and health chat

The **AI emergency chat** is at `http://127.0.0.1:5173/assistant-chat` and the
**AI health assistant** is at `http://127.0.0.1:5173/health-chat`; both are available
from the Assistance menu. They use an OpenAI-compatible chat completions endpoint from
the backend. The application does not save chat transcripts.

By default, the backend uses Ollama locally and does not require a cloud API key.
Install Ollama, download the configured model, then restart FastAPI:

```env
AI_PROVIDER=ollama
AI_MODEL=qwen2.5:0.5b
AI_BASE_URL=http://127.0.0.1:11434/v1/chat/completions
```

Then run:

```powershell
ollama pull qwen2.5:0.5b
```

Ollama must be running at `http://127.0.0.1:11434`. To use an OpenAI-compatible cloud
provider instead, set `AI_PROVIDER=openai_compatible`, `AI_API_KEY`, `AI_MODEL` and
`AI_BASE_URL` in backend-only `backend/.env`, then restart FastAPI. Keep credentials out
of the frontend and source control; the selected provider may process submitted messages.
The health assistant provides general information only; it cannot diagnose, prescribe,
or replace a clinician. For immediate danger in India, call 112; never wait for a chat
response instead of seeking emergency help.

See [MongoDB setup instructions](./docs/mongodb_setup.md) for Atlas configuration,
collections and startup indexes.

### Nearby hospitals and contact details

The **Nearby hospitals** page requests location permission, searches hospitals near the
user through the FastAPI backend, displays a Google map for the selected result, and links
to driving directions. Selecting **Phone and details** fetches that hospital's address,
phone number, website, rating, business status and opening hours from Google Places on
demand. The Google API key stays on the backend. Configure `GOOGLE_PLACES_API_KEY` in
`backend/.env` and restart FastAPI to enable live search and details. The Places API returns
only the public contact details it has available; a phone number may not be listed for
every hospital.

### MongoDB Atlas: step-by-step access

1. Sign in to MongoDB Atlas and create an organization/project for SAFELIFE AI.
2. Create a cluster. Choose a region near the backend deployment and enable backups as required.
3. In **Database Access**, create a database user for the application. Grant the minimum
   `readWrite` access on the `safelife_ai` database; do not use your Atlas owner account.
4. In **Network Access**, allow only the backend server's static egress IP/CIDR. Avoid
   `0.0.0.0/0` except for temporary local development, and remove temporary rules afterward.
5. On the cluster, choose **Connect → Drivers → Python** and copy the URI. URL-encode
   special characters in the database user's password.
6. Copy `backend/.env.example` to `backend/.env`; set the URI and database:

   ```env
   MONGODB_URI=mongodb+srv://<app-user>:<encoded-password>@<cluster-host>/
   MONGODB_DATABASE=safelife_ai
   ```

7. Start FastAPI from `backend`. MongoDB creates the `safelife_ai` database and collections
   on first use; to create it immediately in Atlas, use **Browse Collections → Add My Own
   Data**, enter `safelife_ai` as the database and `users` as the first collection. Its
   MongoDB client, validators and indexes run only on the
   server. Check `http://127.0.0.1:8000/health` for the database connection state.
8. To inspect data, open the Atlas project, select **Database → Browse Collections** (or
   **Browse Collections** from the cluster view), then open the `safelife_ai` database.
9. Select `users` to inspect registered accounts. Password hashes are present for
   authentication and must not be copied or shared.
10. Select `login_logs` to inspect successful/failed login event metadata. This collection
    never stores passwords or JWTs and expires records using the configured retention policy.
11. Select `emergency_requests`, `emergency_contacts`, `emergency_history`, `notifications`,
    `agent_logs` or `admin_audit_logs` to inspect their respective application records.

MongoDB Atlas access is backend-only. Do not put `MONGODB_URI` in `frontend/.env`,
`VITE_*` variables, browser requests or a public repository. Keep Atlas owner credentials
separate from the application database user and application-level ADMIN role.

### Provision the first application administrator

Set `BOOTSTRAP_ADMIN_EMAIL`, `BOOTSTRAP_ADMIN_NAME` and a unique
`BOOTSTRAP_ADMIN_PASSWORD` (minimum 12 characters) in `backend/.env`, then run:

```powershell
cd "C:\Users\Admin\Desktop\SAFELIFE AI\backend"
& ".\.venv\Scripts\python.exe" -m scripts.create_admin
```

Clear the bootstrap password from the environment after setup. Admin sign-in:
`http://127.0.0.1:5173/admin/login`. Public registration always creates a USER account.

## Render deployment

The existing Render Web Service runs the FastAPI backend. Its health endpoint is
`https://safelife-ai-lx0y.onrender.com/health`; the React frontend must be deployed as a
separate Render Static Site. The root `render.yaml` configures that frontend to build from
`frontend/`, publish `dist/`, rewrite client-side routes to `index.html`, and call the
existing backend API.

To create the frontend, select **New > Blueprint Instance** in Render and connect this
repository on the `main` branch. After the Static Site deploys, copy its assigned HTTPS
origin into the backend Web Service's `CORS_ORIGINS` environment variable, alongside
`http://localhost:5173,http://127.0.0.1:5173`, then save and redeploy the backend. Do not
put backend secrets in the Static Site's environment.

## Validation

```powershell
cd "C:\Users\Admin\Desktop\SAFELIFE AI\backend"
& ".\.venv\Scripts\python.exe" -m pytest -q

cd "..\frontend"
$env:PATH="C:\Program Files\nodejs;" + $env:PATH
npm.cmd run build
```
