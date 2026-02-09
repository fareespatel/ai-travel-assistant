# Codebase Guide

A walkthrough of every file in the project, what it does, and how the pieces connect.

---

## How the App Works (Big Picture)

```
User logs in  -->  JWT token stored in browser
                        |
Admin uploads PDF  -->  pdfplumber extracts text  -->  Ollama LLM parses rules  -->  MongoDB stores policy
                        |
Employee searches  -->  Backend loads company policy  -->  Searches flights  -->  Compliance engine scores each flight
                        |
Frontend displays  -->  Compliant (green) / Non-Compliant (red) badges with violation details
```

There are two LangGraph pipelines:
1. **Policy Extraction** -- PDF text goes in, structured rules come out
2. **Flight Search + Compliance** -- Search params go in, scored flights come out

---

## Root Files

| File | What it does |
|------|-------------|
| `docker-compose.yml` | Defines 6 Docker services: MongoDB, Ollama, Backend, Frontend, Langfuse, Langfuse-Postgres. Each has healthchecks and persistent volumes. |
| `Dockerfile` | Backend container -- Python 3.11-slim, installs pip dependencies, runs `docker-entrypoint.sh` then starts uvicorn. |
| `docker-entrypoint.sh` | Startup script that waits for MongoDB and Ollama to be healthy before the backend starts. Prevents crash loops. |
| `Makefile` | Developer shortcuts: `make up` (start everything + pull LLM model), `make down`, `make test`, `make seed`, `make clean`. |
| `requirements.txt` | Python dependencies: FastAPI, LangGraph, LangChain-Ollama, Langfuse, Motor (MongoDB), pdfplumber, passlib, python-jose, etc. |
| `pyproject.toml` | pytest configuration (asyncio mode, test paths). |
| `.env.example` | Template for environment variables. Copied to `.env` automatically on first `make up`. |
| `.gitignore` | Excludes `.env`, `__pycache__`, `node_modules`, etc. from git. |
| `.dockerignore` | Excludes `.git`, `node_modules`, etc. from Docker build context to keep images small. |
| `README.md` | Full project documentation: architecture, setup, API endpoints, demo accounts. |

---

## Backend: `app/`

### `app/main.py` -- Application Entry Point

The FastAPI app itself. On startup it:
1. Connects to MongoDB
2. Seeds demo users (if the users collection is empty)
3. Initialises the Langfuse client (if keys are configured)
4. Registers all API routers

On shutdown it flushes Langfuse traces and closes the MongoDB connection. Also configures CORS so the frontend can talk to the backend.

### `app/config.py` -- Configuration

Every setting (LLM provider, MongoDB URI, JWT secret, Langfuse keys, etc.) is read from environment variables with sensible defaults. The `Config` class acts as a single place to check what's configurable. Validates that Amadeus API keys are present when `FLIGHT_PROVIDER=amadeus`.

---

### `app/agent/` -- LangGraph AI Agent

This is the AI brain of the app. It uses **LangGraph** (a library for building multi-step AI workflows as directed graphs).

#### `app/agent/state.py` -- State Definitions

Defines two TypedDict classes that describe the data flowing through each pipeline:

- **PolicyState** -- Input: `raw_text` (policy document text). Output: `company_name` + `rules`.
- **FlightSearchState** -- Input: `rules`, `employee_role`, `origin`, `destination`, dates, passengers. Output: `compliant_flights` + `non_compliant_flights`.

These are like data contracts -- each node in the graph reads from and writes to these dicts.

#### `app/agent/graph.py` -- Graph Definitions + Runners

Builds two LangGraph `StateGraph` instances:

1. **Policy graph**: `raw_text --> extract_policy --> END`
2. **Flight search graph**: `input --> load_rule --> search_flights --> evaluate_compliance --> END`

Also provides `run_policy_extraction()` and `run_flight_search()` convenience functions that the API routes call. These functions create the graph, invoke it, and return the results. Both are decorated with `@observe()` so each pipeline run shows up as a trace in Langfuse.

#### `app/agent/prompts/` -- Versioned Prompt Templates

Prompt templates live as plain `.txt` files under versioned directories (`v1/`, `v2/`, ...). This makes prompts easy to diff, review, and roll back independently of code changes.

- **`__init__.py`** -- `load_prompt(name, version="v1")` reads a template file from disk. Templates use `__PLACEHOLDER__` markers (e.g. `__VALID_ROLES__`, `__POLICY_TEXT__`) filled in at runtime with `.replace()`.
- **`v1/policy_extraction.txt`** -- The extraction prompt for Llama 3.2 3B. Includes explicit instructions for combining domestic/international flight classes into a union, a role mapping guide, and rules for skipping unrecognised positions.

To create a new prompt version, copy the `v1/` directory to `v2/`, edit the template, and change the `version` parameter in the calling code.

#### `app/agent/nodes.py` -- Node Functions

Each function is one step in a LangGraph pipeline. A node receives the current state, does one thing, and returns updated state:

- **extract_policy_node** -- Calls the policy engine service to send text to the LLM and get structured rules back.
- **load_rule_node** -- Finds the matching policy rule for the employee's role (e.g., "software_engineer" gets the software_engineer rule).
- **search_flights_node** -- Calls the flight search service (mock or Amadeus API).
- **evaluate_compliance_node** -- Runs every found flight through the compliance engine, splits results into compliant vs non-compliant.

---

### `app/api/` -- API Layer

#### `app/api/schemas.py` -- Data Models (Pydantic)

The single source of truth for all data shapes in the app. Defines:

- **Enums**: `FlightClass` (economy, premium_economy, business, first), `EmployeeRole` (intern through c_suite)
- **PolicyRule** -- One rule per employee role: allowed flight classes, max budget, advance booking days, preferred airlines, etc.
- **FlightOption** -- A single flight: airline, times, price, class, stops
- **ComplianceViolation** -- A rule that was broken, with severity "hard" (blocks booking) or "soft" (warning)
- **FlightWithCompliance** -- A flight + its compliance score + violations
- **Request/Response models** -- `FlightSearchRequest`, `FlightSearchResponse`, `PolicyResponse`, etc.

#### `app/api/routes.py` -- Main API Routes

Three endpoints:

- **GET `/api/health`** -- Returns system status (app version, which LLM and flight provider are active).
- **GET `/api/policies/current`** -- Returns the latest policy for the logged-in user's company. Requires JWT auth.
- **POST `/api/policies/upload`** -- Admin uploads a PDF/TXT file. The backend extracts text, sends it to the LLM, stores the extracted rules as a new policy version in MongoDB. Marks all company employees as "policy out of date" so they see the amber banner.
- **POST `/api/flights/search`** -- Authenticated users search flights. The backend loads the company policy, searches for flights, evaluates compliance, and returns scored results. After searching, marks the user's policy as "up to date" (green banner).

#### `app/api/airport_routes.py` -- Airport Autocomplete Endpoint

**GET `/api/airports/search?q=`** -- Searches 149 airports by IATA code, city name, or airport name. Returns top 10 matches. No auth required.

---

### `app/auth/` -- Authentication

#### `app/auth/jwt_handler.py` -- JWT Token Creation/Verification

Two functions:
- `create_access_token(data)` -- Creates a JWT with an expiry (default 8 hours).
- `decode_access_token(token)` -- Decodes and validates a JWT. Raises `JWTError` if expired or tampered.

Uses `python-jose` library with HS256 algorithm.

#### `app/auth/dependencies.py` -- FastAPI Auth Dependencies

Reusable functions that FastAPI injects into route handlers:

- `get_current_user(token)` -- Decodes the JWT from the `Authorization: Bearer` header, looks up the user in MongoDB. Returns the user dict. Used on any authenticated route.
- `require_admin(user)` -- Wraps `get_current_user` and additionally checks `is_admin == True`. Used on admin-only routes like policy upload.

#### `app/auth/routes.py` -- Login + Profile Endpoints

- **POST `/api/auth/login`** -- Takes `username` + `password`, verifies password hash with bcrypt, returns JWT token + user info.
- **GET `/api/auth/me`** -- Returns the current authenticated user's profile (refreshed from database).

---

### `app/data/` -- Static Data

#### `app/data/airports.py` -- Airport Dataset

Contains a list of 149 airports worldwide (US, Europe, Asia, Middle East, etc.) with IATA code, full name, city, and country. Also has a `search_airports(query, limit)` function that does case-insensitive matching against IATA code, city, and airport name.

---

### `app/db/` -- Database Layer

#### `app/db/mongodb.py` -- MongoDB Connection Manager

Three functions using Motor (async MongoDB driver):
- `connect_db()` -- Creates the MongoDB client, gets the database, creates indexes on `users.username` (unique) and `policies.company_id + version` (compound unique).
- `close_db()` -- Closes the connection.
- `get_database()` -- Returns the database instance. Raises error if not connected.

#### `app/db/seed.py` -- Database Seeder

Runs on every app startup. Idempotent -- only inserts data if the collections are empty:
- Seeds 3 demo users from `seed_data.json` (passwords are bcrypt-hashed at seed time).
- Users start with `policy_up_to_date: False` because no policies are pre-loaded.
- Policies are NOT seeded -- the admin uploads them via the UI.

#### `app/db/seed_data.json` -- Seed User Data

JSON file with 3 hardcoded users:

| Username | Role | Company | Admin? |
|----------|------|---------|--------|
| `alice.admin` | manager | Aurora Health | Yes |
| `bob.engineer` | software_engineer | Aurora Health | No |
| `carol.vp` | vp | Meridian Financial | No |

---

### `app/services/` -- Business Logic

#### `app/services/pdf_parser.py` -- PDF/TXT Text Extraction

Takes raw file bytes and extracts plain text:
- **.txt files** -- Decodes as UTF-8.
- **.pdf files** -- Uses `pdfplumber` to extract text from each page, joins with double newlines.
- Cleans up extra whitespace and blank lines.
- Raises `ValueError` if the file is empty, unreadable, or not PDF/TXT.

#### `app/services/metrics.py` -- Extraction Metrics + Langfuse Score Logging

Three dataclasses that track extraction performance:

- **`JSONCleaningMetrics`** -- Records each JSON parsing step: fence removal, brace/bracket repair, regex fallback, which method succeeded, response length.
- **`RuleNormalizationMetrics`** -- Per-rule: original vs normalized role/flight_classes, whether transformation was applied, validation success.
- **`ExtractionMetrics`** -- Aggregates everything: timing (LLM call + total), JSON cleaning, rule counts (total/valid/invalid), normalization counts, success flag.

One helper function:

- **`log_extraction_metrics(metrics)`** -- Iterates the metrics and calls `langfuse_context.score_current_trace(name, value)` for ~16 scores. Wrapped in try/except so Langfuse failures never break the app.

#### `app/services/policy_engine.py` -- LLM Policy Extraction

The AI-powered part. Takes raw policy text and returns structured rules:

1. Builds a detailed prompt telling the LLM (Llama 3.2 3B via Ollama) exactly what JSON structure to return.
2. Sends the prompt using LangChain's `ChatOllama`. The LLM call is timed with `perf_counter()`.
3. Parses the LLM's response through a multi-step pipeline: strip markdown fences → direct JSON parse → brace/bracket repair (for truncated responses) → regex fallback. Each step is tracked in `JSONCleaningMetrics`.
4. Normalizes enum values before Pydantic validation -- `_normalize_role()` and `_normalize_flight_classes()` strip whitespace, lowercase, replace spaces/hyphens with underscores, and apply a fallback map for known LLM quirks (e.g. `"C-Suite"` → `"c_suite"`, `"Economy"` → `"economy"`).
5. Validates each rule through the Pydantic `PolicyRule` model. Skips invalid rules (logs a warning) but fails if zero valid rules remain.
6. Logs ~16 Langfuse scores via `log_extraction_metrics()` on every exit path (success, parse failure, validation failure).

The function is decorated with `@observe()` so the full extraction (prompt + parse + normalization + validation) appears as a single traced span in Langfuse.

#### `app/services/flight_search.py` -- Flight Search Provider

Supports two providers (controlled by `FLIGHT_PROVIDER` env var):

- **mock** -- Generates 12-18 realistic fake flights using a deterministic random seed. The same search always returns the same results. Flights have weighted distributions (50% economy, 25% premium economy, 15% business, 10% first). No API key needed.
- **amadeus** -- Queries the Amadeus Flight Offers Search API for real flight data. Always searches one-way to get per-flight pricing. Deduplicates results by flight number + departure time. Falls back to mock on any error.

#### `app/services/compliance.py` -- Compliance Evaluation Engine

Pure rule-based, no AI. Checks each flight against the employee's policy rule:

1. **Flight class check** -- Hierarchy-aware: if you're allowed "business", you can also book economy and premium economy (anything at or below your max). Uses a rank system: economy(0) < premium_economy(1) < business(2) < first(3).
2. **Budget check** -- Flight price vs. max budget per flight.
3. **Preferred airline check** -- Soft violation (warning only) if the airline isn't in the preferred list.

Compliance score: starts at 1.0, deducts 0.50 per hard violation, 0.15 per soft violation, minimum 0.0.

A flight is "compliant" if it has zero hard violations (soft violations still allow booking).

---

## Frontend: `frontend/src/`

### `frontend/Dockerfile` -- Frontend Container

Node 22-slim, runs `npm ci` for dependencies, starts Vite dev server on port 5173.

### `frontend/src/main.tsx` -- React Entry Point

Renders the `<App />` component into the DOM. Standard React 19 setup.

### `frontend/src/App.tsx` -- Root Component

Wraps everything in `AuthProvider`. The main `AppContent` component:
- Shows a loading spinner while restoring session.
- Shows `LoginPage` if not authenticated.
- Once logged in, shows `Header`, `PolicyUpload` (admin only), `FlightSearch`, and `SearchResults`.
- Checks if the company has a policy on login (sets `hasPolicy` state).
- Clears search results when the user changes (prevents seeing another user's data).

### `frontend/src/contexts/AuthContext.tsx` -- Authentication State

React Context that provides auth state to all components:
- Stores JWT in `localStorage` for session persistence.
- On mount, tries to restore the session by calling `/api/auth/me`.
- Provides `login()`, `logout()`, `refreshUser()`, plus `isAuthenticated`, `isAdmin`, `user`.

### `frontend/src/api/client.ts` -- API Client

All HTTP calls to the backend. Handles:
- Token management (stores/retrieves JWT from `localStorage`).
- Auto-attaches `Authorization: Bearer <token>` header.
- Generic `fetchWithError()` that throws on non-200 responses with the error detail.
- Functions: `login()`, `fetchCurrentUser()`, `checkHealth()`, `uploadPolicy()`, `fetchCurrentPolicy()`, `searchFlights()`, `searchAirports()`.

### `frontend/src/types/index.ts` -- TypeScript Types

All TypeScript interfaces matching the backend's Pydantic models. Also contains static lookup tables:
- `AIRPORTS` -- List of 15 common airports (for fallback).
- `EMPLOYEE_ROLES` -- Value/label pairs for display.
- `FLIGHT_CLASS_LABELS` -- Maps `economy` -> `"Economy"`, etc.
- `ROLE_LABELS` -- Maps `software_engineer` -> `"Software Engineer"`, etc.

### `frontend/src/components/`

#### `LoginPage.tsx` -- Login Form

Username/password form. On submit, calls `login()` from AuthContext. Shows error messages for invalid credentials.

#### `Header.tsx` -- Top Navigation Bar

App title + `UserBadge` component on the right.

#### `UserBadge.tsx` -- User Info Display

Shows the logged-in user's name, role (with readable label), company name, and a logout button. Admin users get a shield icon.

#### `AirportAutocomplete.tsx` -- Airport Search Input

Typeahead input for selecting airports. Debounces keystrokes by 300ms, calls `/api/airports/search`, shows dropdown with IATA code + city + name. Supports keyboard navigation (arrow keys + enter).

#### `PolicyStatusBanner.tsx` -- Policy Status Indicator

Three states:
- **Gray** -- No policy uploaded yet (admin needs to upload one).
- **Green** -- Policy up to date (user has searched with the latest version).
- **Amber** -- Policy updated, search to refresh (a new version was uploaded since the user last searched).

#### `FlightSearch.tsx` -- Search Form

Two airport autocomplete inputs (origin + destination), date pickers, passenger count, and a search button. Hidden when no policy exists (shows a message instead). On submit, calls `/api/flights/search` and passes results up to `App.tsx`.

#### `PolicyUpload.tsx` -- Admin Policy Upload

Only visible to admin users. File picker for PDF/TXT. On upload, calls `/api/policies/upload`. Shows the new policy version number and how many employees were invalidated (need to re-search).

#### `SearchResults.tsx` -- Flight Results Display

Shows a summary bar (X compliant, Y non-compliant, Z total), then a card for each flight:
- Flight number, airline, price, departure/arrival times, duration, stops, class badge.
- Compliance score bar (green if compliant, red if not).
- **Compliant** (green badge) or **Non-Compliant** (red badge).
- Hard violations shown in red (e.g., "Price $500 exceeds limit of $150").
- Soft violations shown in amber (e.g., "Spirit Airlines is not a preferred airline").

---

## Tests: `tests/`

| File | Tests | What it covers |
|------|-------|---------------|
| `conftest.py` | -- | Shared fixtures: async test client (patches MongoDB to use test DB), JWT tokens for each demo user, sample policy text, `seed_test_policies` fixture. |
| `test_auth.py` | 15 | JWT creation/decode, login with valid/invalid credentials, `/me` endpoint, admin vs non-admin access. |
| `test_airports.py` | 16 | Airport search function (exact IATA match, city search, partial matching) + API endpoint. |
| `test_api.py` | 17 | Health endpoint, policy current/upload endpoints, flight search endpoint, error cases. |
| `test_mongodb.py` | 6 | Seed data integrity (correct number of users, correct fields, unique usernames). |
| `test_compliance.py` | 10 | Compliance engine: budget violations, class violations (hierarchy-aware), preferred airline soft violations, score calculation. |
| `test_flight_search.py` | 6 | Mock flight provider: deterministic results, correct airport codes, valid prices, sorted output. |
| `test_pdf_parser.py` | 5 | PDF/TXT text extraction: valid files, empty files, unsupported types, encoding errors. |

Run all tests: `make test`

---

## Sample Policies: `sample_policies/`

| File | Description |
|------|-------------|
| `aurora_health_policy_v1.pdf` | Aurora Health travel policy. Engineer max $150/flight, economy only. Good for demo -- most flights will be non-compliant. |
| `aurora_health_policy_v2.pdf` | Updated Aurora Health policy. Engineer max $800/flight, premium economy allowed. Shows how re-uploading changes compliance results. |
| `meridian_financial_policy_v1.pdf` | Meridian Financial policy for VP-level travel with higher budgets. |

---

## Data Flow: End to End

### 1. Admin uploads a policy

```
Admin uploads PDF
    --> app/api/routes.py (upload_policy)
        --> app/services/pdf_parser.py (extract text from PDF)
        --> app/agent/graph.py (run_policy_extraction)          [traced in Langfuse]
            --> app/agent/nodes.py (extract_policy_node)
                --> app/services/policy_engine.py (sends text to Ollama LLM)  [LLM call traced]
                    --> Ollama (Llama 3.2 3B) returns JSON rules
        --> MongoDB: insert new policy document (versioned)
        --> MongoDB: set policy_up_to_date = False for all company employees
```

### 2. Employee searches for flights

```
Employee submits search form
    --> frontend/src/api/client.ts (searchFlights)
        --> app/api/routes.py (search_flights)
            --> MongoDB: load latest policy for user's company
            --> app/agent/graph.py (run_flight_search)              [traced in Langfuse]
                --> app/agent/nodes.py (load_rule_node) -- find rule for user's role
                --> app/agent/nodes.py (search_flights_node)
                    --> app/services/flight_search.py (mock or Amadeus)
                --> app/agent/nodes.py (evaluate_compliance_node)
                    --> app/services/compliance.py (check each flight)
            --> MongoDB: set user's policy_up_to_date = True
            --> Return scored flights to frontend
    --> frontend/src/components/SearchResults.tsx (display results)
```

---

## Langfuse (LLM Observability)

Langfuse v2 runs as a self-hosted service inside Docker. It gives you a dashboard to see every LLM call the app makes.

### Setup

After `make up`, open **http://localhost:3001**, create an account (local only, no emails sent), create a project, and copy the API keys into your `.env`:

```
LANGFUSE_PUBLIC_KEY=pk-lf-...
LANGFUSE_SECRET_KEY=sk-lf-...
LANGFUSE_HOST=http://localhost:3001
```

Then restart the backend (`docker compose restart backend`).

### What Gets Traced

| Action | Trace name | What you see in Langfuse |
|--------|-----------|--------------------------|
| Admin uploads a policy | `policy-extraction-pipeline` | Full prompt sent to Llama, raw LLM response, latency, token count |
| Employee searches flights | `flight-search-pipeline` | Pipeline run with role, origin, destination, compliance results |

### Docker Services

| Container | Port | Purpose |
|-----------|------|---------|
| `langfuse` | 3001 | Langfuse web UI + API |
| `langfuse-postgres` | 5433 | Postgres database for Langfuse's own data (separate from MongoDB) |

### Code Touchpoints

- `app/main.py` -- Initialises/shuts down the Langfuse client on app startup/shutdown
- `app/agent/graph.py` -- `@observe()` decorator on both pipeline runners
- `app/services/policy_engine.py` -- `@observe()` on extraction + generation spans, logs ~16 custom scores per extraction
- `app/services/metrics.py` -- Dataclasses + `log_extraction_metrics()` helper that calls `langfuse_context.score_current_trace()`

---

## Key Design Decisions

- **MongoDB over Postgres** -- Policy rules are nested arrays of objects with optional fields. This maps naturally to MongoDB documents. Versioning is just inserting a new document.
- **No pre-seeded policies** -- Only users are seeded. Policies are uploaded by admin through the UI, which triggers the LLM extraction. This demonstrates the full AI pipeline.
- **Ollama (local LLM)** -- No cloud API keys needed for core AI functionality. The Llama 3.2 3B model runs locally inside Docker.
- **Langfuse v2 (not v3)** -- v3 requires 6 extra containers (ClickHouse, Redis, MinIO, etc.). v2 needs just 2 (Langfuse + Postgres), keeping the setup lightweight.
- **Hierarchy-aware compliance** -- If your policy allows "business" class, you can also book economy and premium economy. The system doesn't flag lower classes as violations.
- **Hard vs soft violations** -- Hard violations (wrong class, over budget) make a flight non-compliant. Soft violations (non-preferred airline) are just warnings.
- **Deterministic mock flights** -- Same search params always return the same fake flights, so demos are reproducible.
