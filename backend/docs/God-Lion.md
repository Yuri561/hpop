# # H-POP Backend — GodLion

**Project:** Haitian Pop & Entertainment | Talent Competition 2027  
**Assigned developer:** GodLion  
**Scope:** Payments and candidate media APIs

## Shared backend setup

- Python + FastAPI + Supabase Python SDK.
- PostgreSQL custom schema: `hpop`.
- Existing table: `hpop.candidates`.
- Import shared settings from `config.config` and use the existing `get_supabase()` dependency rather than creating a separate database client.
- Agree on application IDs, candidate ownership checks and table definitions with Yuri before implementing integrations.

## 1. Payments module

Implement registration-fee collection and verification.

- Ages 12–15: **500 HTG**.
- Ages 16–25: **500 HTG**.
- Determine eligibility and fees on the server from the candidate's verified age; never trust an amount supplied by the frontend.
- Record application ID, amount, currency, provider transaction reference, status and timestamps.
- Suggested statuses: `pending`, `paid`, `failed`, `refunded`.
- Verify provider callbacks/webhooks and prevent duplicate payment processing.
- Payment does not guarantee candidate selection.
- Do not store card details or payment credentials.

Proposed endpoints:

| Method | Endpoint | Purpose |
|---|---|---|
| POST | /api/v1/applications/{id}/payments | Initialize payment |
| GET | /api/v1/applications/{id}/payments | Check payment status |
| POST | /api/v1/payments/webhook | Verify provider events |

**Provider:** See about finding an api that allows MonCash. Test in sandbox mode first.

## 2. Media module

Implement candidate photo and audition-video uploads (registration step 2).

- Use a private Supabase Storage bucket; keep file metadata and object paths in the database.
- Associate files with the correct application and enforce ownership/authorized staff access.
- Validate content type, actual file format and maximum file size; agree on exact limits at your own descretion.
- Use generated object names and short-lived signed URLs for authorized viewing.
- Support replacement/removal and clean up orphaned uploads.
- H-POP accepts minors: never make candidate photos or videos publicly accessible by default.

Proposed endpoints:

| Method | Endpoint | Purpose |
|---|---|---|
| POST | /api/v1/applications/{id}/media | Upload or initiate upload |
| GET | /api/v1/applications/{id}/media | List authorized media |
| DELETE | /api/v1/applications/{id}/media/{media_id} | Remove media |

## 3. Suggested files

Follow the existing project structure; proposed separation:

```text
routers/payments.py
routers/media.py
schemas/payment.py
schemas/media.py
services/payment_service.py
services/media_service.py
repositories/payment_repository.py
repositories/media_repository.py
tests/test_payments.py
tests/test_media.py
```

Proposed database tables: `hpop.payments` and `hpop.candidate_media`, linked to `hpop.applications` once the application model is finalized.

## 4. Development rules

- Work on separate feature branches (e.g. `feature/payments`, `feature/media`).
- Keep business logic outside route handlers. Use Pydantic request/response models.
- Do not commit `.env`, database passwords, API secrets, or real candidate data.
- Keep credentials server-side; use a development environment and synthetic test data.
- Verify permissions, ownership and failure cases, not just successful requests.
- Coordinate migrations, API contracts and dependencies with Yuri before merging.
- Document configuration variable names in `.env.example` using placeholders only.
- Submit pull requests for review.

## Deliverables

- [ ] Payments routes, service and validation.
- [ ] Media routes, service and validation.
- [ ] Proposed database migrations and storage configuration.
- [ ] Tests for success, errors, unauthorized access and duplicate payments.
- [ ] API documentation through FastAPI/OpenAPI.
- [ ] Short setup notes and pull requests for review.

All endpoint names, proposed tables and file paths above are working conventions to tested before implementation.
