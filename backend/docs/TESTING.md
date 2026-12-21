# H-POP | Testing Guide

**Purpose:** Verify each layer of the H-POP backend independently, then verify the complete API contract.  
**Framework:** Python unittest + FastAPI TestClient.

## 1. Current testing progress

Based on developer-reported results, not an independent source-code audit:

- [x] Supabase connectivity query succeeded.
- [x] Candidate create, read by ID, list and update repository tests passed.
- [ ] Confirm automated delete repository test result (implementation discussed).
- [x] All five candidate endpoints manually tested in Swagger.
- [ ] Run automated API tests (latest attempt stopped at missing FastAPI import).
- [ ] Add independent fixtures, automatic cleanup and negative tests.
- [ ] Add service unit tests, authorization, payments and media coverage.

The goal is a repeatable suite, not simply a successful manual request.

## 2. Environment and test safety

Always run commands from `H-pop/backend` in the activated virtual environment.

```powershell
python -c "import sys; print(sys.executable)"
python -m pip show fastapi
python -m pip show httpx
```

If needed:

```powershell
python -m pip install -r requirements.txt
# If these are absent from requirements.txt:
python -m pip install fastapi uvicorn httpx
```

Do not run integration tests against production or a shared client database. Use a dedicated test/development Supabase project with only synthetic data. Never commit test credentials. TestClient does not require a running Uvicorn server, but its real dependencies may still connect to Supabase.

## 3. Types of tests

| Type | Tests | Example |
| --- | --- | --- |
| Schema unit | Pydantic validation in isolation | age=11 rejected |
| Service unit | Business rules using fake/mock repository | Missing candidate handled correctly |
| Repository integration | Real development database | Insert, read, update, delete |
| API contract | HTTP request/response via TestClient, ideally with dependency overrides for isolation | GET returns 200 and list |
| End-to-end | Actual frontend + development API/database/storage/sandbox payment provider | Complete registration |

Use mocks or fakes to avoid a live database for unit tests. Keep real database integration tests as a separate suite.

## 4. Commands

### Database connectivity smoke test

```powershell
python -m database_test.test_connection
```

Expected: successful connection; an empty response list is valid.

### Repository tests

Existing class names from development:

```powershell
python -m unittest tests.test_candidate_repository.TestCreateCandidate -v
python -m unittest tests.test_candidate_repository.TestCreateMultipleCandidates -v
python -m unittest tests.test_candidate_repository.TestGetCandidate -v
python -m unittest tests.test_candidate_repository.TestGetAllCandidate -v
python -m unittest tests.test_candidate_repository.TestUpdateCandidate -v
python -m unittest tests.test_candidate_repository.TestDeleteCandidate -v
```

Run an individual method:

```powershell
python -m unittest tests.test_candidate_repository.TestGetCandidate.test_get_nonexistent_candidate -v
```

Run all repository tests (can create, update and delete synthetic rows):

```powershell
python -m unittest tests.test_candidate_repository -v
```

### API tests

```powershell
python -m unittest tests.test_candidate_routes -v
python -m unittest tests.test_candidate_routes.CandidateAPITestCase.test_get_candidates -v
```

### All tests

After fixtures and test database isolation are in place:

```powershell
python -m unittest discover -s tests -p "test_*.py" -v
```

Keep class and method names synchronized with the actual files. Test method names must start with `test_`. Avoid database writes at module level or directly inside a class body.

## 5. Candidate repository test checklist

| Operation | Scenario | Expected result |
| --- | --- | --- |
| Create | Valid synthetic candidate | Dictionary with generated UUID and created_at; fields match |
| Create multiple | Three valid synthetic candidates | Three distinct IDs and retrievable records |
| Get by ID | Existing fixture | Correct candidate dictionary |
| Get by ID | Random unused UUID | None |
| List | Empty isolated dataset | [] |
| List | Multiple fixtures | List containing fixture IDs |
| Update | City/name change | Correct updated record; unchanged fields remain unchanged |
| Update | No matching UUID | None |
| Update | Empty payload | ValueError (current repository contract) |
| Delete | Delete fixture | True; subsequent retrieval returns None |
| Delete | Nonexistent fixture | False |
| Database error | Simulated failure | Error propagated; never silently treated as not found |

List assertions should compare known fixture IDs, not an exact total in a shared database. Add pagination tests once list pagination is implemented.

## 6. Candidate API endpoint test checklist

Base URL: `/api/v1/candidates`. Recommended method names below can be placed in `CandidateAPITestCase`.

| Test method | Request | Expected status and assertion |
| --- | --- | --- |
| test_get_candidates | GET base | 200; JSON list; records include id |
| test_get_empty_candidates | GET base with isolated empty fixtures | 200; [] |
| test_get_candidate_by_id | GET /{fixture_id} | 200; matching ID |
| test_get_nonexistent_candidate | GET /{unused_uuid} | 404 |
| test_get_invalid_candidate_id | GET /not-a-uuid | 422 |
| test_create_candidate | POST base with valid JSON | 201; UUID returned; submitted fields match |
| test_create_underage_candidate | POST age=11 | 422; no insertion |
| test_create_overage_candidate | POST age=26 | 422; no insertion |
| test_create_invalid_talent | POST invalid category | 422 |
| test_create_missing_required_field | POST without full_name | 422 |
| test_update_candidate | PATCH /{fixture_id} with changed city | 200; new value; unchanged fields preserved |
| test_update_nonexistent_candidate | PATCH /{unused_uuid} with valid body | 404 |
| test_update_empty_payload | PATCH /{fixture_id} with {} | 400 under current route contract |
| test_update_invalid_uuid | PATCH /invalid | 422 |
| test_update_null_required_field | PATCH required field set to null | Target: 422 after explicit-null validation is added |
| test_update_restricted_field | PATCH immutable ID or restricted age | Target: reject with 422 after strict schemas are implemented |
| test_delete_candidate | DELETE /{fixture_id} | 204; empty body; follow-up GET returns 404 |
| test_delete_nonexistent_candidate | DELETE /{unused_uuid} | 404 |
| test_delete_invalid_uuid | DELETE /invalid | 422 |

The DELETE contract assumes the recommended 204 endpoint has been implemented. The target validation tests for restricted and explicit-null fields may initially fail until those protections are added. Do not change expected statuses just to make a broken implementation pass.

### Starter example — API list test

```python
import unittest
from fastapi.testclient import TestClient
from main import app


class CandidateAPITestCase(unittest.TestCase):

    def setUp(self):
        self.client = TestClient(app)
        self.addCleanup(self.client.close)

    def test_get_candidates(self):
        response = self.client.get("/api/v1/candidates")

        self.assertEqual(response.status_code, 200)

        data = response.json()
        self.assertIsInstance(data, list)

        for candidate in data:
            self.assertIn("id", candidate)
            self.assertIn("full_name", candidate)


if __name__ == "__main__":
    unittest.main(verbosity=2)
```

This is deliberately a starter example, not the entire test suite. Implement the remaining tests from the checklist. The example uses real dependencies; use test database isolation or override the service dependency.

### Request examples for future tests

- GET: `self.client.get("/api/v1/candidates")`
- POST: `self.client.post("/api/v1/candidates", json=payload)`
- PATCH: `self.client.patch(f"/api/v1/candidates/{candidate_id}", json=payload)`
- DELETE: `self.client.delete(f"/api/v1/candidates/{candidate_id}")`

Example synthetic payload:

```json
{
  "full_name": "HPOP API Test Candidate",
  "age": 19,
  "gender": null,
  "city_commune": "Saint-Marc",
  "talent_category": "Rap",
  "height_cm": null,
  "weight_kg": null,
  "talent_description": "Synthetic integration test"
}
```

Check the exact field requirements and allowed enum values in the current schema.

## 7. Arrange, Act, Assert (AAA)

1. **Arrange:** Create a temporary fixture and capture its generated UUID; initialize the test client or repository.
2. **Act:** Execute exactly the operation being tested.
3. **Assert:** Compare actual values/status codes with expected ones. For changes, read again to verify persistence.

| Assertion | Use |
| --- | --- |
| assertEqual(actual, expected) | Status, ID or field value |
| assertIsNone(value) | No matching record |
| assertIsNotNone(value) | Record exists |
| assertIsInstance(value, list) | Response type |
| assertIn(key, dictionary) | Required field |
| assertTrue(value) | Successful Boolean operation |
| assertFalse(value) | Expected false result |
| assertRaises(ErrorType) | Expected exception |

## 8. Fixtures, cleanup and isolation

Replace hardcoded UUIDs with test-generated records over time. Each write test should create and clean up only its own synthetic records. Register cleanup immediately after successful creation, even if a later assertion fails. For example, after capturing the fixture's UUID:

```python
self.addCleanup(self.repository.delete_candidate, candidate_id)
```

Use this only against the test project and for IDs created by that test. A delete test may already have removed its fixture, so cleanup should tolerate an absent record. Never wipe a whole table to prepare a test.

For isolated router tests, use `app.dependency_overrides[get_candidate_service]` to supply a fake service with predictable results; reset overrides in cleanup so later tests are unaffected. For service unit tests, inject a mocked repository.

## 9. Future module tests

### Authentication and authorization — Yuri

- [ ] Missing/expired/invalid token rejected.
- [ ] Candidate can access only authorized records; another candidate's data cannot be read or modified.
- [ ] Candidate list and destructive endpoints require the appropriate staff permissions.
- [ ] Privileged roles cannot be assigned through ordinary registration.
- [ ] Server errors do not leak secrets or candidate PII.

### Payment routes — GodLion

- [ ] Fee boundaries: 12 & 15 → 250 HTG; 16 & 25 → 500 HTG.
- [ ] Ineligible ages rejected; amount/currency derived from trusted server data.
- [ ] Sandbox payment initialization and verified webhook success.
- [ ] Invalid webhook signature, mismatched amount/currency and unknown transaction rejected.
- [ ] Replayed webhook does not double-process payment.
- [ ] Failed/pending/refunded state transitions handled.
- [ ] No payment secrets or card information stored/logged.

### Media routes — GodLion

- [ ] Authorized photo/video upload and correct application association.
- [ ] Reject invalid type, oversized file and unauthorized access.
- [ ] Private storage object cannot be accessed anonymously.
- [ ] Signed viewing URL expires; cross-candidate access rejected.
- [ ] Removal/replacement and orphan cleanup handled.
- [ ] Use synthetic media only; no real minors' images in tests.

### Competition / application / consent

- [ ] Registration open/closed rules and eligibility verified.
- [ ] Duplicate application prevented at database/service boundary.
- [ ] Guardian consent workflow enforced for applicable minors before final submission.
- [ ] Required payment/media/consent state checked before final submission.
- [ ] Status transitions and staff-only judging operations validated.

## 10. Troubleshooting

| Error | First check |
| --- | --- |
| ModuleNotFoundError: fastapi | Activate venv; install with python -m pip |
| ModuleNotFoundError: database | Run from backend root using -m |
| PGRST106 Invalid schema | Check exposed schemas and correct development project |
| Permission denied | Check narrowly scoped database grants and RLS/authorization |
| 404 on GET /candidates | Include the full /api/v1/candidates prefix |
| 422 | Inspect validation details and enum/field values |
| 500 after PATCH | Check empty/null payload validation and database constraints |

Dependency deprecation warnings do not themselves mean a failed test. Track them and test upgrades in development.

## Definition of done

A module is ready for integration when happy paths, negative cases, status contracts, permission boundaries and cleanup are verified; tests can run repeatedly without relying on shared records; and test results are documented for code review. Manual Swagger success is a milestone, not a substitute for automated regression tests.
