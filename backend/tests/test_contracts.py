import unittest
from uuid import uuid4

from fastapi.testclient import TestClient
from pydantic import ValidationError

from config.config import Settings
from dependencies.candidate_dependencies import get_candidate_service
from enums.enums import TalentCategory
from main import app
from schemas.candidate_schema import CandidateUpdate
from start.env_guards import StartupConfigError, validate_startup_settings


class FakeCandidateService:
    def __init__(self):
        self.existing_id = uuid4()

    def delete_candidate(self, candidate_id):
        return candidate_id == self.existing_id


class BackendContractsTestCase(unittest.TestCase):
    def setUp(self):
        self.fake_service = FakeCandidateService()
        app.dependency_overrides[get_candidate_service] = lambda: self.fake_service
        self.client = TestClient(app)

    def tearDown(self):
        app.dependency_overrides.clear()

    def test_talent_category_matches_frontend(self):
        self.assertEqual(
            {item.value for item in TalentCategory},
            {"Chante", "Rap", "Dans", "Mizik", "Komedi", "Lòt"},
        )

    def test_candidate_update_rejects_extra_fields(self):
        with self.assertRaises(ValidationError):
            CandidateUpdate(unknown_field="nope")

    def test_candidate_update_rejects_explicit_null_on_non_nullable_field(self):
        with self.assertRaises(ValidationError):
            CandidateUpdate(full_name=None)

    def test_delete_candidate_returns_204_no_body(self):
        response = self.client.delete(f"/api/v1/candidates/{self.fake_service.existing_id}")
        self.assertEqual(response.status_code, 204)
        self.assertEqual(response.content, b"")

    def test_request_id_header_is_attached(self):
        response = self.client.get("/health")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.headers.get("X-Request-ID"))

        custom = self.client.get("/health", headers={"X-Request-ID": "trace-abc-123"})
        self.assertEqual(custom.headers.get("X-Request-ID"), "trace-abc-123")

    def test_startup_env_guards_reject_invalid_config(self):
        bad_url = Settings(
            _env_file=None,
            supabase_url="not-a-url",
            supabase_key="valid-placeholder-key",
        )
        with self.assertRaises(StartupConfigError):
            validate_startup_settings(bad_url)

        bad_ttl = Settings(
            _env_file=None,
            supabase_url="https://example.supabase.co",
            supabase_key="valid-placeholder-key",
            media_signed_url_ttl_seconds=10,
        )
        with self.assertRaises(StartupConfigError):
            validate_startup_settings(bad_ttl)
