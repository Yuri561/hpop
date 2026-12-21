# H-POP | Architecture & Project Structure

**Haitian Pop & Entertainment — Talent Competition 2027**  
**Maintainers:** Yuri (backend architecture and candidate module), GodLion (payments and media)  
**Status:** Development / MVP

> TALAN OU. POTANSYÈL OU. SÈN NAN AP TANN OU.

## 1. Project overview

H-POP provides a digital registration and competition-management platform for Haitian talent aged 12–25. The planned registration flow is candidate information, photos/videos, guardian consent and rules, payment, and final verification.

The candidate CRUD API is implemented and all five endpoints have been manually tested in Swagger. Payments, media, authentication, application management and administrative workflows are separate modules to integrate. The current API is for development only.

## 2. Technology stack

| Layer | Technology |
| --- | --- |
| Frontend | React, TypeScript, Vite, Tailwind CSS |
| Backend | Python, FastAPI |
| Validation | Pydantic v2, Python Enum |
| Database | Supabase PostgreSQL, custom schema `hpop` |
| Database access | Supabase Python SDK / Data API |
| Storage | Supabase Storage (planned media integration) |
| Testing | unittest, FastAPI TestClient, httpx |
| Version control | Git and GitHub |

## 3. Project structure

The tree reflects the files discussed during development and proposed organization. Align filenames with the actual repository before creating or renaming files. Items marked planned are not claims of implementation.

```text
H-pop/
├── frontend/
│   ├── public/
│   ├── src/
│   │   ├── components/
│   │   ├── pages/
│   │   ├── services/                    # Proposed API client
│   │   ├── types/
│   │   ├── App.tsx
│   │   └── main.tsx
│   ├── package.json
│   └── vite.config.ts
├── backend/
│   ├── config/
│   │   └── config.py                   # Validated environment settings
│   ├── database/
│   │   └── database.py                 # get_supabase()
│   ├── database_test/
│   │   └── test_connection.py
│   ├── enums/
│   │   └── enums.py                    # TalentCategory
│   ├── schemas/
│   │   ├── candidate_schema.py
│   │   ├── payment_schema.py           # Planned
│   │   └── media_schema.py             # Planned
│   ├── repositories/
│   │   ├── candidate_repository.py
│   │   ├── payment_repository.py       # Planned
│   │   └── media_repository.py         # Planned
│   ├── services/
│   │   ├── candidate_services.py
│   │   ├── payment_service.py          # Planned
│   │   └── media_service.py            # Planned
│   ├── dependencies/
│   │   └── candidate_dependencies.py
│   ├── routers/
│   │   ├── candidates.py
│   │   ├── payments.py                 # Planned
│   │   └── media.py                    # Planned
│   ├── tests/
│   │   ├── __init__.py
│   │   ├── test_candidate_repository.py
│   │   ├── test_candidate_routes.py
│   │   ├── test_candidate_service.py   # Planned
│   │   ├── test_payments.py            # Planned
│   │   └── test_media.py               # Planned
│   ├── migrations/                     # Recommended versioned SQL changes
│   ├── main.py
│   ├── requirements.txt
│   ├── .env.example
│   └── .env                            # Local only; never commit
├── docs/
│   ├── ARCHITECTURE.md
│   ├── TESTING.md
│   └── GODLION.md                     # Developer assignment
├── .gitignore
└── README.md
```

Use `__init__.py` in Python package directories as appropriate. Invoke backend modules from the backend root so imports resolve consistently.

## 4. Layered architecture

```mermaid
flowchart TD
    A[React frontend] -->|HTTP JSON| B[FastAPI router]
    B --> C[Pydantic request validation]
    C --> D[CandidateService]
    D --> E[CandidateRepository]
    E --> F[Supabase Data API]
    F --> G[(hpop.candidates)]
    G --> F --> E --> D --> B
    B -->|Validated response and HTTP status| A
```

| Layer | Responsibility | Must not do |
| --- | --- | --- |
| Config | Read and validate environment variables | Hardcode or expose secrets |
| Database client | Construct configured Supabase client | Implement competition rules |
| Schemas | Validate input and shape output | Execute database queries |
| Repository | Execute table operations and return database results | Raise HTTP-specific exceptions |
| Service | Coordinate operations, enforce business rules and authorization as appropriate | Duplicate database queries or basic schema validation |
| Dependencies | Construct and inject client, repository and service | Implement business logic |
| Router | Handle HTTP requests, permissions, status codes and response models | Duplicate repository logic |

Dependency chain: `get_supabase()` → `get_candidate_repository()` → `get_candidate_service()` → route handler. The candidate service currently delegates to the repository; add business rules when competition requirements are finalized.

## 5. Candidate API contract

Base path: `/api/v1/candidates`.

| HTTP method | Path | Service method | Repository method | Success |
| --- | --- | --- | --- | --- |
| POST | /api/v1/candidates | register_candidate | create_candidate | 201 |
| GET | /api/v1/candidates | list_candidates | get_all_candidates | 200; [] is valid |
| GET | /api/v1/candidates/{candidate_id} | get_candidate | get_candidate_by_id | 200 |
| PATCH | /api/v1/candidates/{candidate_id} | update_candidate | update_candidate | 200 |
| DELETE | /api/v1/candidates/{candidate_id} | delete_candidate | delete_candidate | 204, no body (recommended contract) |

Missing ID: 404; invalid UUID or request body: 422; empty PATCH: 400. Confirm actual status codes against Swagger. If DELETE still uses 200 in the implementation, agree on the contract before changing clients/tests.

Repository return values: create → dict; get by ID / update → dict or None; list → list[dict]; delete → bool.

### Candidate schemas

- `CandidateCreate`: full_name, age (12–25), gender (optional), city_commune, talent_category, optional height_cm and weight_kg, talent_description as configured.
- `CandidateUpdate`: partial editable attributes only; omit immutable ID, created_at and restricted age. Reject explicit nulls for non-nullable fields. Use `model_dump(mode="json", exclude_unset=True)` for partial updates.
- `CandidateResponse`: UUID, candidate attributes and database-generated timestamp.

Match actual talent enum values in the frontend, backend and database. The agreed examples so far include Rap and Chante; verify the exact spelling of Dans/Danse and all approved categories against the latest code. Avoid collecting height/weight unless necessary.

## 6. Database and upcoming modules

Existing: `hpop.candidates`, with UUID primary key and creation timestamp.

Proposed model (confirm columns, constraints, foreign keys and lifecycle before building):

| Table | Responsibility | Status |
| --- | --- | --- |
| hpop.candidates | Candidate personal information | Existing |
| hpop.competitions | Competition editions and registration windows | Planned |
| hpop.applications | Links candidates to competition editions; status | Planned |
| hpop.consents | Guardian consent and rules acceptance | Planned |
| hpop.payments | Amount, currency, verified provider reference, status | GodLion |
| hpop.candidate_media | Private storage object references and metadata | GodLion |
| hpop.auditions | Scheduling and competition stages | Planned |
| hpop.evaluations | Judge scoring and feedback | Planned |

Plan a unique application constraint per candidate and competition where appropriate. Establish an ownership model linked to authenticated users. Coordinate payment and media foreign keys with the application model instead of inventing independent candidate identifiers. Record schema changes as migrations reviewed by both developers.

Business rules: eligible ages 12–25; registration fee 250 HTG (12–15) or 500 HTG (16–25); calculate fees on the server; payment does not guarantee selection. Confirm guardian consent procedures and competition rules before public launch.

## 7. Local development

From the repository root (Windows PowerShell):

```powershell
cd backend
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

If dependencies are missing during setup, install the project packages (FastAPI, Uvicorn, Supabase, pydantic-settings, python-dotenv, httpx) and update requirements using the activated environment.

Local `.env` values (placeholders; actual values stay private):

```dotenv
SUPABASE_URL=https://your-development-project.supabase.co
SUPABASE_KEY=your-development-server-key
DATABASE_SCHEMA=hpop
DATABASE_URL=
```

`DATABASE_URL` is optional unless using a direct PostgreSQL connection. Ensure the Settings model recognizes each configured variable and the Data API exposes the intended custom schema with appropriately limited grants.

```powershell
python -m database_test.test_connection
python -m uvicorn main:app --reload
```

Swagger: http://127.0.0.1:8000/docs  
Health: http://127.0.0.1:8000/health (process liveness, not database readiness unless implemented)

Frontend (separate terminal):

```powershell
cd frontend
npm install
npm run dev
```

## 8. Team workflow and release gates

- Yuri: candidate API, architecture, auth, database contracts, testing and integration.
- GodLion: payment and media APIs, corresponding tests, provider/storage integration (see developer assignment).
- Use feature branches and pull requests. Review migrations and API contracts before merging.
- Share development project access, not production credentials. Keep real candidate data out of tests, logs and repository.
- Protect secrets with .gitignore; document placeholders in .env.example only.
- Use authentication and server-side ownership/admin checks before exposing candidate endpoints. UUIDs alone are not access control; privileged Supabase keys bypass RLS.
- Use private candidate media, authorized signed access, file validation, consent safeguards, verified payment callbacks and duplicate-event protection.
- Before production: finish automated tests, input validation, pagination, explicit access controls, privacy/consent process, deployment settings and monitoring.

See [TESTING.md](TESTING.md) for the test plan and commands.
