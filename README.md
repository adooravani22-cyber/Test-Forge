# TestForge

**Automated Software Testing & Performance Benchmarking Platform**

TestForge is a full-stack developer tool for testing REST APIs, validating responses with structured assertions, running controlled asynchronous load tests, and analyzing historical test runs through an interactive dashboard.

## Architecture Overview

```text
TestFroge/
├── backend/
│   ├── app/
│   │   ├── api/          # FastAPI routes (API, load tests, history, demo target)
│   │   ├── core/         # Environment-based configuration
│   │   ├── database/     # SQLAlchemy engine, session management, init_db
│   │   ├── models/       # TestRun, RequestResult, SavedTestCase ORM models
│   │   ├── schemas/      # Pydantic request/response validation schemas
│   │   ├── services/     # API tester, async load tester, validator, metrics
│   │   └── utils/        # URL validation, SSRF IP checks, header redaction
│   ├── tests/            # Pytest unit & integration suite
│   ├── pytest.ini
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/   # Layout & navigation
│   │   ├── pages/        # Overview, API Tester, Load Testing, Test History
│   │   ├── services/     # Fetch API client
│   │   └── styles/       # Graphite laboratory theme
│   └── package.json
├── .env.example
└── README.md
```

## Key Engineering & Safety Decisions

- **SSRF & Destination Controls**: Outgoing requests validate `http`/`https` schemes, resolve hostnames via `socket.getaddrinfo()`, and block private, link-local (`169.254.0.0/16`), and reserved IPs while preserving `localhost` / `127.0.0.1` / `::1` for local demo testing. Both API tests and load tests set `follow_redirects=False` so redirects cannot bypass destination policies.
- **Load Test Guardrails**: Load tests are restricted to `GET` requests against allow-listed hosts (`ALLOWED_LOAD_TEST_HOSTS`). Server-side caps enforce max `20` concurrent requests, max `500` total requests, and max `10s` timeout.
- **Sensitive Header Redaction**: Request and response headers (`Authorization`, `X-API-Key`, `X-Auth-Token`, `Cookie`, `Set-Cookie`, `Proxy-Authorization`) are redacted (`[REDACTED]`) before persisting to SQLite.
- **CSV Formula Injection Protection**: Exported CSV cells starting with `=`, `+`, `-`, or `@` are prefixed with `'` to prevent spreadsheet formula execution.
- **Local Demo Target (`/demo/*`)**: Built-in safe endpoints (`/demo/health`, `/demo/items`, `/demo/validate`, `/demo/delay`, `/demo/error`) allow testing without external dependencies.

## Environment Variables

Copy `.env.example` to `.env` if you want to customize defaults:
- `DATABASE_URL` (default: `sqlite:///./testforge.db`)
- `ALLOWED_LOAD_TEST_HOSTS` (default: `localhost,127.0.0.1,::1`)
- `MAX_CONCURRENT_REQUESTS` (capped at `20`)
- `MAX_TOTAL_REQUESTS` (capped at `500`)
- `MAX_REQUEST_TIMEOUT_SECONDS` (capped at `10.0`)
- `CORS_ORIGINS` (default: `http://localhost:5173,http://127.0.0.1:5173`)

## First-Time Setup & Running Locally (Windows PowerShell)

### 1. Backend Setup & Launch

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```

Swagger / OpenAPI docs: `http://127.0.0.1:8000/docs`

### 2. Frontend Setup & Launch (in a second terminal)

```powershell
cd frontend
npm.cmd install
npm.cmd run dev
```

Open `http://localhost:5173` in your browser.

### 3. Running Backend Tests

```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -v
```
