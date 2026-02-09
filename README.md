# AI Travel Policy Assistant

A multi-tenant corporate travel compliance platform. Upload your company's travel policy, and the system extracts rules using a local LLM, then evaluates flight options against those rules in real time -- with per-employee compliance scoring, role-based access, and a full React frontend.

---

## Architecture

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│                              DOCKER COMPOSE                                      │
├─────────────────────────────────────────────────────────────────────────────────┤
│                                                                                  │
│  ┌────────────────────────────────────────────────────────────────────────────┐ │
│  │                         FRONTEND CONTAINER                                  │ │
│  │                    React 19 + TypeScript + Tailwind                        │ │
│  │                         Port 5173                                          │ │
│  │  ┌──────────────┐ ┌──────────────┐ ┌──────────────┐ ┌──────────────┐      │ │
│  │  │  LoginPage   │ │ FlightSearch │ │SearchResults │ │ PolicyUpload │      │ │
│  │  └──────────────┘ └──────────────┘ └──────────────┘ └──────────────┘      │ │
│  └────────────────────────────────────────┬───────────────────────────────────┘ │
│                                           │ REST + JWT                          │
│  ┌────────────────────────────────────────▼───────────────────────────────────┐ │
│  │                         BACKEND CONTAINER                                   │ │
│  │                    FastAPI (Python 3.11) - Port 8000                       │ │
│  │                                                                             │ │
│  │  ┌─────────────────────────────────────────────────────────────────────┐   │ │
│  │  │                         API Layer                                    │   │ │
│  │  │  ┌────────────┐  ┌────────────┐  ┌────────────┐  ┌────────────┐    │   │ │
│  │  │  │ Auth Routes│  │Policy Route│  │Flight Route│  │Airport Route│   │   │ │
│  │  │  │ /auth/*    │  │/policies/* │  │/flights/*  │  │/airports/* │    │   │ │
│  │  │  └────────────┘  └────────────┘  └────────────┘  └────────────┘    │   │ │
│  │  └─────────────────────────────────────────────────────────────────────┘   │ │
│  │                                                                             │ │
│  │  ┌─────────────────────────────────────────────────────────────────────┐   │ │
│  │  │                    LangGraph Agent Pipelines                         │   │ │
│  │  │  ┌─────────────────────────────┐  ┌─────────────────────────────────┐│   │ │
│  │  │  │  Policy Extraction Pipeline │  │    Flight Search Pipeline       ││   │ │
│  │  │  │                             │  │                                 ││   │ │
│  │  │  │  ┌─────────┐  ┌──────────┐  │  │  ┌─────────┐  ┌─────────────┐  ││   │ │
│  │  │  │  │ Extract │─▶│ Extract  │  │  │  │ Load    │─▶│ Search      │  ││   │ │
│  │  │  │  │ Text    │  │ Policy   │  │  │  │ Rule    │  │ Flights     │  ││   │ │
│  │  │  │  └─────────┘  └────┬─────┘  │  │  └─────────┘  └──────┬──────┘  ││   │ │
│  │  │  │       │            │        │  │                      │         ││   │ │
│  │  │  │  pdfplumber    LLM JSON     │  │              ┌───────▼───────┐ ││   │ │
│  │  │  │                extraction   │  │              │  Compliance   │ ││   │ │
│  │  │  │                             │  │              │  Evaluation   │ ││   │ │
│  │  │  └─────────────────────────────┘  │              └───────────────┘ ││   │ │
│  │  │                                   └─────────────────────────────────┘│   │ │
│  │  └─────────────────────────────────────────────────────────────────────┘   │ │
│  │                                                                             │ │
│  │  ┌─────────────────────────────────────────────────────────────────────┐   │ │
│  │  │                       Services Layer                                 │   │ │
│  │  │  ┌────────────┐  ┌────────────┐  ┌────────────┐  ┌────────────┐    │   │ │
│  │  │  │ PDF Parser │  │  Policy    │  │ Compliance │  │  Flight    │    │   │ │
│  │  │  │ pdfplumber │  │  Engine    │  │  Engine    │  │  Search    │    │   │ │
│  │  │  └────────────┘  └────────────┘  └────────────┘  └────────────┘    │   │ │
│  │  │  ┌────────────┐  ┌────────────┐                                     │   │ │
│  │  │  │  Metrics   │  │   JWT      │                                     │   │ │
│  │  │  │  Tracking  │  │  Handler   │                                     │   │ │
│  │  │  └────────────┘  └────────────┘                                     │   │ │
│  │  └─────────────────────────────────────────────────────────────────────┘   │ │
│  └───────┬─────────────────┬─────────────────┬─────────────────┬──────────────┘ │
│          │                 │                 │                 │                 │
│          │                 │                 │                 │                 │
│  ┌───────▼───────┐ ┌───────▼───────┐ ┌───────▼───────┐ ┌───────▼───────┐       │
│  │   MONGODB     │ │    OLLAMA     │ │   LANGFUSE    │ │    FLIGHT     │       │
│  │  CONTAINER    │ │   CONTAINER   │ │   CONTAINER   │ │   PROVIDER    │       │
│  │               │ │               │ │               │ │               │       │
│  │  MongoDB 7    │ │  Qwen 2.5 7B  │ │  Langfuse 2   │ │ Mock/Amadeus  │       │
│  │  Port 27017   │ │  Port 11434   │ │  Port 3001    │ │   (External)  │       │
│  │               │ │               │ │               │ │               │       │
│  │  - Users      │ │  - Policy     │ │  - Traces     │ │  - Real-time  │       │
│  │  - Policies   │ │    Extraction │ │  - Metrics    │ │    Flights    │       │
│  │  - Sessions   │ │  - JSON Gen   │ │  - Scores     │ │  - Pricing    │       │
│  └───────────────┘ └───────────────┘ └───────┬───────┘ └───────────────┘       │
│                                              │                                   │
│                                      ┌───────▼───────┐                          │
│                                      │   POSTGRES    │                          │
│                                      │   CONTAINER   │                          │
│                                      │               │                          │
│                                      │ PostgreSQL 17 │                          │
│                                      │  Port 5433    │                          │
│                                      │               │                          │
│                                      │ Langfuse DB   │                          │
│                                      └───────────────┘                          │
│                                                                                  │
└─────────────────────────────────────────────────────────────────────────────────┘

  Data Flows:
  ───────────
  Policy Upload:  PDF/TXT ──▶ extract_text_node (pdfplumber) ──▶ extract_policy_node (Ollama LLM) ──▶ MongoDB
  Flight Search:  Search Params ──▶ load_rule_node ──▶ search_flights_node ──▶ evaluate_compliance_node ──▶ Scored Results
  Observability:  LLM Calls ──▶ Langfuse ──▶ PostgreSQL (traces, metrics, scores)
```

The system is built around **LangGraph**, which orchestrates two multi-step agent pipelines:

1. **Policy Extraction Pipeline** (`build_policy_graph`)
   - `extract_text_node` -- Extracts raw text from PDF/TXT via pdfplumber
   - `extract_policy_node` -- Sends text to Qwen 2.5 7B model, returns structured rules
   
   The full pipeline runs as: `file_bytes/filename → extract_text → extract_policy → END`

2. **Flight Search Pipeline** (`build_flight_search_graph`)
   - `load_rule_node` -- Loads the applicable policy rule for the employee's role
   - `search_flights_node` -- Queries the flight provider (mock or Amadeus)
   - `evaluate_compliance_node` -- Checks each flight against policy rules
   
   The full pipeline runs as: `input → load_rule → search_flights → evaluate_compliance → END`

No cloud API keys are required for the core AI functionality -- **Ollama** serves the LLM locally.

---

## Tech Stack

| Component       | Technology                              |
|-----------------|-----------------------------------------|
| AI Agent        | LangGraph                               |
| LLM             | Qwen 2.5 7B via Ollama                  |
| LLM Observability | Langfuse                              |
| Backend         | FastAPI (Python 3.11)                   |
| Frontend        | React 19 + TypeScript + Tailwind CSS    |
| Database        | MongoDB 7 (Motor async driver)          |
| Auth            | JWT (python-jose) + bcrypt (passlib)    |
| PDF Processing  | pdfplumber                              |
| Flight Data     | Mock (built-in) / Amadeus API           |
| Validation      | Pydantic v2                             |
| Container       | Docker + Docker Compose                 |

---

## Quick Start

```bash
git clone <repo-url>
cd ai-travel-assistant
make up
```

This will:
- Copy `.env.example` to `.env` if it does not already exist
- Build and start all six services (MongoDB, Ollama, Langfuse, Postgres, Backend, Frontend)
- Pull the Qwen 2.5 7B model into Ollama (first run takes a few minutes)
- Seed the database with demo users

Once running:

| Service     | URL                              |
|-------------|----------------------------------|
| Frontend    | http://localhost:5173            |
| Backend API | http://localhost:8000            |
| API Docs    | http://localhost:8000/docs       |
| Langfuse    | http://localhost:3001            |
| MongoDB     | mongodb://localhost:27017        |

---

## Demo Accounts

The database is seeded with three users across two companies. Passwords are stored in `app/db/seed_data.json`.

| Username       | Role              | Company            | Admin |
|----------------|-------------------|--------------------|-------|
| alice.admin    | manager           | Aurora Health      | Yes   |
| bob.engineer   | software_engineer | Aurora Health      | No    |
| carol.vp       | vp                | Meridian Financial | No    |

Admin users (alice.admin) can upload policy documents, which the LLM parses into structured rules. Each upload creates a new version and invalidates all company employees' cached compliance state.

---

## API Endpoints

All endpoints are under `/api`. Authenticated routes require a `Bearer` token from the login endpoint.

| Method | Path                    | Auth    | Description                                    |
|--------|-------------------------|---------|------------------------------------------------|
| POST   | `/api/auth/login`       | None    | Username/password login, returns JWT + user info |
| GET    | `/api/auth/me`          | Bearer  | Current user profile                           |
| GET    | `/api/airports/search`  | None    | Airport autocomplete (`?q=`), max 10 results   |
| GET    | `/api/policies/current` | Bearer  | Latest policy for the user's company           |
| POST   | `/api/policies/upload`  | Admin   | Upload PDF/TXT, LLM extracts rules, versioned  |
| POST   | `/api/flights/search`   | Bearer  | Search flights with compliance scoring         |
| GET    | `/api/health`           | None    | System status and provider info                |

### Authentication Flow

The backend uses OAuth2PasswordBearer with JWT tokens. Passwords are hashed with bcrypt via passlib. Tokens expire after 8 hours by default (configurable via `JWT_EXPIRE_MINUTES`).

```
POST /api/auth/login  (username + password)
    --> JWT token

All subsequent requests:
    Authorization: Bearer <token>
```

### Flight Search

Authenticated users search by origin/destination airports and travel dates. The backend automatically loads the latest company policy for the user's role -- no manual `policy_id` or role selection is needed.

Each flight result includes a compliance score (0.0 to 1.0) and any violations categorized as `hard` (blocks booking) or `soft` (warning only).

### Policy Upload (Admin Only)

Admin users can upload a new travel policy PDF or TXT file. The system runs a LangGraph pipeline:
1. `extract_text_node` -- Extracts text from PDF/TXT via pdfplumber
2. `extract_policy_node` -- Sends text to the LLM for structured rule extraction
3. Stores the new policy as the next version in MongoDB
4. Invalidates all company employees' `policy_up_to_date` flag so the next search uses the new rules

---

## Frontend

The React frontend provides a complete user interface:

- **LoginPage** -- Username/password form
- **AuthContext** -- JWT stored in localStorage with automatic session restore
- **Header + UserBadge** -- Displays name, role, company; shield icon for admins
- **AirportAutocomplete** -- 300ms debounced search with keyboard navigation
- **PolicyStatusBanner** -- Gray when no policy exists, green when up to date, amber when a new policy requires re-search
- **FlightSearch** -- Airport autocomplete inputs, date pickers, submit to search
- **SearchResults** -- Compliance score bars (green/amber/red) with violation details
- **PolicyUpload** -- Admin-only panel showing current version and invalidated employee count after upload

---

## How It Works

1. **Login** -- User authenticates and receives a JWT token, stored in the browser.
2. **Load profile** -- The app fetches the user profile and their company's latest policy.
3. **Search flights** -- User enters airports and dates. The backend loads the company policy for the user's role, searches for flights, runs compliance checks, and returns scored results.
4. **Admin uploads new policy** -- Policy version is incremented, all company employees are marked out of date.
5. **Re-search** -- Next search automatically evaluates against the new policy version.

---

## Project Structure

```
ai-travel-assistant/
├── app/
│   ├── main.py                  # FastAPI app with lifespan (MongoDB connect + seed)
│   ├── config.py                # All config from environment variables
│   ├── api/
│   │   ├── routes.py            # Policy + flight search endpoints
│   │   ├── schemas.py           # Pydantic models (all data contracts)
│   │   └── airport_routes.py    # Airport autocomplete endpoint
│   ├── agent/
│   │   ├── graph.py             # LangGraph graph definitions + runners
│   │   ├── state.py             # LangGraph state definitions (PolicyState, FlightSearchState)
│   │   └── nodes.py             # LangGraph node functions (extract_text, extract_policy, load_rule, etc.)
│   ├── auth/
│   │   ├── jwt_handler.py       # JWT create/decode
│   │   ├── dependencies.py      # FastAPI deps (get_current_user, require_admin)
│   │   └── routes.py            # Login + /me endpoints
│   ├── data/
│   │   └── airports.py          # 149 airports dataset + search function
│   ├── db/
│   │   ├── mongodb.py           # Motor async connection manager
│   │   ├── seed.py              # Idempotent database seeder
│   │   └── seed_data.json       # 3 users (policies uploaded via UI)
│   └── services/
│       ├── pdf_parser.py        # PDF/TXT text extraction (used by extract_text_node)
│       ├── policy_engine.py     # LLM-powered policy extraction
│       ├── compliance.py        # Deterministic compliance engine
│       ├── flight_search.py     # Mock + Amadeus flight providers
│       └── metrics.py           # Langfuse metrics, model config, and observability
├── frontend/
│   ├── src/
│   │   ├── App.tsx              # Root with AuthProvider
│   │   ├── contexts/AuthContext.tsx
│   │   ├── components/
│   │   │   ├── LoginPage.tsx
│   │   │   ├── Header.tsx
│   │   │   ├── UserBadge.tsx
│   │   │   ├── AirportAutocomplete.tsx
│   │   │   ├── PolicyStatusBanner.tsx
│   │   │   ├── FlightSearch.tsx
│   │   │   ├── SearchResults.tsx
│   │   │   └── PolicyUpload.tsx
│   │   ├── api/client.ts        # Axios API client
│   │   └── types/index.ts       # TypeScript type definitions
│   ├── Dockerfile
│   └── package.json
├── tests/
│   ├── conftest.py              # Shared fixtures (test DB, tokens, client)
│   ├── test_auth.py             # 12 tests (JWT, login, /me)
│   ├── test_airports.py         # 16 tests (search + API)
│   ├── test_api.py              # 15 tests (health, policy, flights)
│   ├── test_mongodb.py          # 9 tests (seed data)
│   ├── test_compliance.py       # 10 tests (compliance engine)
│   ├── test_flight_search.py    # 6 tests (mock provider)
│   └── test_pdf_parser.py       # 5 tests (text extraction)
├── sample_policies/             # 3 sample policy documents (PDF)
├── questions/                   # Technical Q&A docs
├── docker-compose.yml           # 6 services (MongoDB, Ollama, Langfuse, Postgres, Backend, Frontend)
├── Dockerfile                   # Backend image (Python 3.11-slim)
├── docker-entrypoint.sh         # MongoDB + Ollama readiness waits
├── Makefile                     # Dev commands
├── requirements.txt
└── .env.example
```

---

## Configuration

Copy the environment template and edit as needed:

```bash
cp .env.example .env
```

### Environment Variables

| Variable               | Default                                          | Description                                      |
|------------------------|--------------------------------------------------|--------------------------------------------------|
| `LLM_PROVIDER`         | `ollama`                                         | LLM backend (`ollama` supported)                 |
| `OLLAMA_BASE_URL`      | `http://localhost:11434`                         | Ollama server URL                                |
| `OLLAMA_MODEL`         | `qwen2.5:7b`                                     | Model for policy extraction                      |
| `OLLAMA_NUM_CTX`       | `8192`                                           | Context window size (tokens)                     |
| `OLLAMA_NUM_PREDICT`   | `4096`                                           | Max tokens to generate                           |
| `OLLAMA_TEMPERATURE`   | `0.0`                                            | Sampling temperature (0.0-2.0)                   |
| `OLLAMA_TOP_P`         | `0.9`                                            | Nucleus sampling probability mass                |
| `OLLAMA_TOP_K`         | `40`                                             | Top-k tokens to consider                         |
| `OLLAMA_REPEAT_PENALTY`| `1.1`                                            | Repetition penalty                               |
| `OLLAMA_SEED`          | (empty)                                          | Random seed for reproducibility                  |
| `PROMPT_VERSION`       | `v1`                                             | Prompt template version for A/B testing          |
| `FLIGHT_PROVIDER`      | `mock`                                           | `mock` for demo data, `amadeus` for live flights |
| `AMADEUS_CLIENT_ID`    | (empty)                                          | Required when `FLIGHT_PROVIDER=amadeus`          |
| `AMADEUS_CLIENT_SECRET`| (empty)                                          | Required when `FLIGHT_PROVIDER=amadeus`          |
| `LANGFUSE_PUBLIC_KEY`  | (empty)                                          | Langfuse public key for LLM observability        |
| `LANGFUSE_SECRET_KEY`  | (empty)                                          | Langfuse secret key                              |
| `LANGFUSE_HOST`        | `http://localhost:3001`                          | Langfuse server URL                              |
| `CORS_ORIGINS`         | `http://localhost:3000,http://localhost:5173`    | Comma-separated allowed origins                  |
| `LOG_LEVEL`            | `INFO`                                           | Python logging level                             |
| `MONGODB_URI`          | `mongodb://localhost:27017/travel_assistant`     | MongoDB connection string                        |
| `MONGODB_DB_NAME`      | `travel_assistant`                               | Database name                                    |
| `JWT_SECRET`           | (change in production)                           | JWT signing key                                  |
| `JWT_ALGORITHM`        | `HS256`                                          | JWT algorithm                                    |
| `JWT_EXPIRE_MINUTES`   | `480`                                            | Token expiry in minutes (8 hours)                |
| `APP_ENVIRONMENT`      | `development`                                    | Environment name (development/staging/production)|
| `APP_VERSION`          | `1.0.0`                                          | Application version                              |
| `APP_RELEASE`          | (empty)                                          | Release identifier (e.g., git commit hash)       |

### Flight Provider Options

- **`mock`** -- Generates realistic fake flight data seeded by the search parameters. Deterministic: the same search always returns the same results. No API key required. Ideal for development and demos.
- **`amadeus`** -- Queries the Amadeus Flight Offers Search API for real flight data. Requires a free API key from [developers.amadeus.com](https://developers.amadeus.com). Falls back to mock on failure.

---

## Multi-Tenant Policy System

Two companies are seeded (users only -- no pre-baked policies). Admin uploads policies via the UI.

- **Aurora Health** -- alice.admin uploads policy
- **Meridian Financial** -- (needs an admin user to upload)

Policies define per-role rules covering:
- Allowed flight classes (economy, premium economy, business, first)
- Budget caps per trip
- Advance booking requirements
- Preferred airlines
- Approval thresholds

When an admin uploads a new policy document, the system:
1. Extracts and parses rules via the LLM
2. Stores the result as the next version (e.g., v2)
3. Sets `policy_up_to_date = false` for all employees in that company
4. The frontend displays an amber banner prompting re-search

Sample policy documents are included in `sample_policies/` for testing uploads.

---

## Testing

75 tests across 7 files, all passing.

Run in Docker (recommended -- requires MongoDB):

```bash
make test
```

### Test Coverage

| File                    | Tests | Covers                               |
|-------------------------|-------|--------------------------------------|
| `test_auth.py`          | 15    | JWT creation/decode, login, /me      |
| `test_airports.py`      | 16    | Airport search logic + API endpoint  |
| `test_api.py`           | 17    | Health, policy, flight endpoints     |
| `test_mongodb.py`       | 6     | Seed data integrity                  |
| `test_compliance.py`    | 10    | Compliance engine rules              |
| `test_flight_search.py` | 6     | Mock flight provider                 |
| `test_pdf_parser.py`    | 5     | PDF/TXT text extraction              |

---

## Makefile Commands

| Command      | Description                                              |
|--------------|----------------------------------------------------------|
| `make up`    | Start all services (MongoDB + Ollama + Backend + Frontend) |
| `make down`  | Stop all services                                        |
| `make seed`  | Re-seed database (drop and re-insert)                    |
| `make test`  | Run 75 tests in Docker                                   |
| `make clean` | Remove caches and temp files                             |

---

## Docker Services

The `docker-compose.yml` defines six services:

| Service           | Image                | Port  | Purpose                                    |
|-------------------|----------------------|-------|--------------------------------------------|
| mongodb           | mongo:7              | 27017 | User and policy data store                 |
| ollama            | ollama/ollama:latest | 11434 | Local LLM serving (Qwen 2.5 7B)            |
| langfuse          | langfuse/langfuse:2  | 3001  | LLM observability and metrics dashboard    |
| langfuse-postgres | postgres:17          | 5433  | Langfuse database backend                  |
| backend           | Custom (Python 3.11) | 8000  | FastAPI application                        |
| frontend          | Custom (Node)        | 5173  | React development server                   |

The backend container uses a readiness script (`docker-entrypoint.sh`) that waits for both MongoDB and Ollama to be healthy before starting the FastAPI server. The database is automatically seeded on first startup via the FastAPI lifespan handler.

### Service Dependencies

```
frontend ──▶ backend ──▶ mongodb
                    ──▶ ollama
                    ──▶ langfuse ──▶ langfuse-postgres
```

