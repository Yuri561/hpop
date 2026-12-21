[HPOP-README (1).md](https://github.com/user-attachments/files/36651299/HPOP-README.1.md)
<!-- H-POP PROJECT README -->
<h1 align="center">H-POP 🇭🇹</h1>
<h3 align="center">Haitian Pop &amp; Entertainment</h3>

<p align="center">
  <strong>TALAN OU. POTANSYÈL OU. SÈN NAN AP TANN OU.</strong>
</p>

<p align="center">
  A digital platform for discovering, developing and showcasing the next generation of Haitian talent.
</p>

<p align="center">
  <img src="https://img.shields.io/badge/React-20232A?style=for-the-badge&logo=react&logoColor=61DAFB" alt="React" />
  <img src="https://img.shields.io/badge/TypeScript-3178C6?style=for-the-badge&logo=typescript&logoColor=white" alt="TypeScript" />
  <img src="https://img.shields.io/badge/Vite-646CFF?style=for-the-badge&logo=vite&logoColor=white" alt="Vite" />
  <img src="https://img.shields.io/badge/Tailwind_CSS-06B6D4?style=for-the-badge&logo=tailwindcss&logoColor=white" alt="Tailwind CSS" />
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python" />
  <img src="https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white" alt="FastAPI" />
  <img src="https://img.shields.io/badge/Supabase-3FCF8E?style=for-the-badge&logo=supabase&logoColor=white" alt="Supabase" />
  <img src="https://img.shields.io/badge/PostgreSQL-4169E1?style=for-the-badge&logo=postgresql&logoColor=white" alt="PostgreSQL" />
  <img src="https://img.shields.io/badge/Status-In_Development-F59E0B?style=for-the-badge" alt="In development" />
</p>

<p align="center">
  <a href="#about-h-pop">About</a> •
  <a href="#project-structure">Structure</a> •
  <a href="#getting-started">Getting started</a> •
  <a href="#api-reference">API</a> •
  <a href="#testing">Testing</a> •
  <a href="#roadmap">Roadmap</a>
</p>

---

## About H-POP

**H-POP — Haitian Pop & Entertainment** is an initiative committed to discovering, training and promoting emerging Haitian artists through an organized talent competition, artistic development and performance opportunities.

Our mission is to make creative opportunities accessible to young Haitians and establish a sustainable platform for artistic expression, cultural pride and professional growth.

> Nou kwè chak jèn ki gen talan merite yon chans pou li briye.

## Talent Competition 2027

- Eligibility: young performers aged **12–25**.
- Professional experience is not required.
- Talent areas include singing, dance, rap, artistic interpretation and stage performance.
- Planned competition stages: preselection, audition, training, semifinals and final.

| Age group | Registration fee |
| --- | ---: |
| 12–15 | 250 HTG |
| 16–25 | 500 HTG |

Payment does not guarantee selection.

The proposed registration experience consists of five steps:

1. **Kandida** — Candidate information.
2. **Foto & videyo** — Photo and audition-video submission.
3. **Responsab & règ** — Guardian information, consent and competition rules.
4. **Peman** — Registration fee and payment verification.
5. **Verifye** — Review and final application submission.

## Platform features

### Current development

- React/TypeScript competition website with responsive registration interface, FAQ and participant dashboard design.
- Supabase PostgreSQL database with the candidates table.
- FastAPI candidate CRUD endpoints.
- Pydantic request and response schemas, UUIDs and talent-category enumeration.
- Repository and service layers with dependency injection.
- Repository integration tests; all five candidate endpoints manually verified in Swagger.
- Automated route testing in development.

### Planned

- Authentication, account ownership and role-based authorization.
- Competition editions and application lifecycle management.
- Guardian consent and rules acceptance.
- Secure photos and audition-video submission.
- Registration payment processing and verification.
- Administrative candidate review and audition workflows.
- Frontend-to-backend integration, notifications and production hardening.

## Technology stack

| Layer | Technologies |
| --- | --- |
| Frontend | React, TypeScript, Vite, Tailwind CSS |
| Backend | Python, FastAPI, Pydantic v2 |
| Database | PostgreSQL, Supabase Python SDK |
| Storage | Supabase Storage (planned) |
| Testing | unittest, FastAPI TestClient, httpx |
| Collaboration | Git, GitHub, pull requests |

## Architecture

```mermaid
flowchart LR
    A[React frontend] -->|HTTP and JSON| B[FastAPI routers]
    B --> C[Candidate service]
    C --> D[Candidate repository]
    D --> E[Supabase Data API]
    E --> F[(PostgreSQL)]
```

The project follows layered architecture:

- **Schemas:** validate input and shape API responses.
- **Repositories:** communicate with the database.
- **Services:** enforce business rules and coordinate operations.
- **Dependencies:** inject database clients, repositories and services.
- **Routers:** HTTP endpoints, status codes and authorization.

See [Architecture & Project Structure](docs/ARCHITECTURE.md) for the detailed design.

## Project structure

```text
H-pop/
├── frontend/
│   ├── public/
│   ├── src/
│   │   ├── components/
│   │   ├── pages/
│   │   └── App.tsx
│   └── package.json
├── backend/
│   ├── config/
│   │   └── config.py
│   ├── database/
│   │   └── database.py
│   ├── database_test/
│   │   └── test_connection.py
│   ├── enums/
│   │   └── enums.py
│   ├── schemas/
│   │   └── candidate_schema.py
│   ├── repositories/
│   │   └── candidate_repository.py
│   ├── services/
│   │   └── candidate_services.py
│   ├── dependencies/
│   │   └── candidate_dependencies.py
│   ├── routers/
│   │   └── candidates.py
│   ├── tests/
│   │   ├── test_candidate_repository.py
│   │   └── test_candidate_routes.py
│   ├── .env.example
│   ├── requirements.txt
│   └── main.py
├── docs/
│   ├── ARCHITECTURE.md
│   ├── TESTING.md
│   └── GODLION.md
├── .gitignore
└── README.md
```

The tree reflects the current development design. Confirm exact filenames and directories against the repository.

## Getting started

### Prerequisites

- Python (use the version supported by the installed dependencies).
- Node.js compatible with the project's Vite version, and npm.
- Git.
- A separate Supabase development project.

Clone the repository using its GitHub clone URL and open the project root.

### 1. Backend setup (Windows PowerShell)

```powershell
cd backend
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

If a required package is missing, install it in the active environment and update the dependency file. The backend uses FastAPI, Uvicorn, Supabase, Pydantic settings, dotenv and httpx.

### 2. Configure the environment

Create `backend/.env` using the variables in `.env.example`:

```dotenv
SUPABASE_URL=https://your-development-project.supabase.co
SUPABASE_KEY=your-development-server-key
DATABASE_SCHEMA=hpop
DATABASE_URL=
```

The direct PostgreSQL database URL is optional when communicating solely through the Supabase SDK. Settings and API permissions must match the selected schema and test environment.

Never commit real credentials or share privileged keys with the frontend.

### 3. Start the backend

```powershell
python -m database_test.test_connection
python -m uvicorn main:app --reload
```

| Resource | Local address |
| --- | --- |
| API | http://127.0.0.1:8000 |
| Swagger UI | http://127.0.0.1:8000/docs |
| ReDoc | http://127.0.0.1:8000/redoc |
| Health check | http://127.0.0.1:8000/health |

### 4. Start the frontend

In a separate terminal from the project root:

```powershell
cd frontend
npm install
npm run dev
```

Open the local URL displayed by Vite. To build the frontend:

```powershell
npm run build
```

## API reference

Candidate routes use the prefix `/api/v1/candidates`.

| Method | Endpoint | Description | Expected success |
| --- | --- | --- | --- |
| POST | /api/v1/candidates | Register a candidate | 201 |
| GET | /api/v1/candidates | List candidates | 200 |
| GET | /api/v1/candidates/{candidate_id} | Retrieve a candidate | 200 |
| PATCH | /api/v1/candidates/{candidate_id} | Partially update a candidate | 200 |
| DELETE | /api/v1/candidates/{candidate_id} | Delete a candidate | 204 (recommended contract) |

An empty list is a valid 200 response. Missing candidates return 404; invalid inputs return 422; an empty PATCH request returns 400. Check Swagger for the currently implemented DELETE status before integrating clients.

Example synthetic candidate registration:

```json
{
  "full_name": "HPOP API Test Candidate",
  "age": 19,
  "gender": null,
  "city_commune": "Saint-Marc",
  "talent_category": "Rap",
  "height_cm": null,
  "weight_kg": null,
  "talent_description": "Synthetic development candidate"
}
```

Candidate IDs and creation timestamps are generated by the database.

## Testing

Execute from the backend root with the virtual environment active:

```powershell
python -m database_test.test_connection
python -m unittest tests.test_candidate_repository -v
python -m unittest tests.test_candidate_routes -v
```

The current repository integration tests may create or change synthetic records. Run them only against an isolated development/test project. Automated HTTP tests are still being developed.

See [Testing Guide](docs/TESTING.md) for individual commands, expected responses, fixtures, cleanup and future test coverage.

## Roadmap

- [x] Configure Supabase and environment settings.
- [x] Implement candidate schemas and validation.
- [x] Implement repository, service and dependency layers.
- [x] Implement candidate CRUD routes.
- [x] Manually verify all five candidate endpoints in Swagger.
- [ ] Complete automated API regression tests and test cleanup.
- [ ] Authentication and authorization.
- [ ] Competition and application management.
- [ ] Guardian consent and rules.
- [ ] Media uploads and private storage.
- [ ] Payment integration and verified transactions.
- [ ] Dashboard and audition management APIs.
- [ ] Frontend integration, production security and deployment.

## Security and participant privacy

H-POP accepts minors. The application must protect participant information, consent records and private audition media.

- Keep privileged Supabase keys, payment provider credentials and passwords server-side.
- Implement authentication and enforce ownership/role-based authorization on all protected endpoints.
- Use development credentials and synthetic test data; do not expose actual candidate information in logs or GitHub.
- Verify payments server-side; do not trust prices or payment status from the frontend.
- Keep participant media private, validate uploads and restrict access.
- Finalize guardian consent procedures and data retention rules before launch.

**Development only:** Do not expose the current unrestricted CRUD routes publicly until production safeguards are implemented.

## Team and contributions

| Developer | Responsibilities |
| --- | --- |
| Yuri — [@yuri561](https://github.com/yuri561) | Architecture, database, candidate module, authentication, API testing and integration |
| GodLion | Payment and media modules, associated storage/provider integrations and tests |

GodLion's assignment: [Developer Handoff](docs/GODLION.md).

Create feature branches, follow existing layer conventions, document migrations and API contracts, test changes, then submit a pull request for review. Never commit .env, virtual environments, build outputs, or sensitive data.

## Documentation

- [Architecture](docs/ARCHITECTURE.md)
- [Testing](docs/TESTING.md)
- [GodLion's developer notes](docs/GODLION.md)

Place those documents in the docs directory before using the relative links.

---

<h2 align="center">AYITI GEN TALAN. 🇭🇹</h2>
<p align="center"><strong>TALAN OU. POTANSYÈL OU. SÈN NAN AP TANN OU.</strong></p>
<p align="center">H-POP • Haitian Pop &amp; Entertainment</p>
