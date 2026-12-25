"""
H-POP Candidate API Integration Tests

Tests candidate registration, retrieval, updates,
request validation, and HTTP response contracts.

Framework: unittest
API Client: FastAPI TestClient
Database: Supabase
"""

import unittest
from uuid import UUID, uuid4

from fastapi.testclient import TestClient
from main import app


class CandidateAPITestCase(unittest.TestCase):

    BASE_URL = "/api/v1/candidates"

    # ==========================================================
    # SHARED TEST SETUP
    # ==========================================================

    def setUp(self):
        self.client = self.enterContext(TestClient(app))

    # ==========================================================
    # TEST HELPERS AND FIXTURES
    # ==========================================================

    def get_candidate_payload(self, **overrides):
        """
        Generate valid candidate data.

        Individual fields can be overridden for specific tests.
        """

        candidate_data = {
            "full_name": "HPOP Test Candidate",
            "age": 19,
            "city_commune": "Saint-Marc",
            "talent_category": "Rap",
            "talent_description": "API integration testing"
        }

        candidate_data.update(overrides)

        return candidate_data

    def post_candidate(self, candidate_data):
        """
        Submit candidate data and register cleanup
        if a candidate is successfully created.
        """

        response = self.client.post(
            self.BASE_URL,
            json=candidate_data
        )

        if response.status_code == 201:
            candidate_id = response.json().get("id")

            if candidate_id:
                self.addCleanup(
                    self.delete_test_candidate,
                    candidate_id
                )

        return response

    def create_test_candidate(self, **overrides):
        """
        Create a temporary candidate for integration testing.
        """

        candidate_data = self.get_candidate_payload(**overrides)

        response = self.post_candidate(candidate_data)

        self.assertEqual(
            response.status_code,
            201,
            response.text
        )

        candidate = response.json()

        self.assertIn("id", candidate)

        return candidate

    def delete_test_candidate(self, candidate_id):
        """
        Automatically clean up temporary candidate records.
        """

        response = self.client.delete(
            f"{self.BASE_URL}/{candidate_id}"
        )

        self.assertIn(
            response.status_code,
            [200, 204],
            response.text
        )

    def assert_validation_error(self, response, location, error_type):
        """
        Verify the location and type of a validation error.
        """

        self.assertEqual(
            response.status_code,
            422,
            response.text
        )

        data = response.json()

        self.assertIn("detail", data)
        self.assertIsInstance(data["detail"], list)

        matching_errors = [
            error
            for error in data["detail"]
            if error["loc"] == location
        ]

        self.assertTrue(
            matching_errors,
            f"No validation error found at {location}"
        )

        self.assertIn(
            error_type,
            [error["type"] for error in matching_errors]
        )

    # ==========================================================
    # GET ALL CANDIDATES
    # ==========================================================

    def test_get_candidates(self):

        candidate = self.create_test_candidate()

        response = self.client.get(self.BASE_URL)

        self.assertEqual(response.status_code, 200)

        data = response.json()

        self.assertIsInstance(data, list)

        for item in data:
            self.assertIn("id", item)
            self.assertIn("full_name", item)

        candidate_ids = [
            item["id"] for item in data
        ]

        self.assertIn(candidate["id"], candidate_ids)

        print(f"\nTotal candidates returned: {len(data)}")

    # ==========================================================
    # GET CANDIDATE BY ID
    # ==========================================================

    def test_get_candidate_by_id(self):

        candidate = self.create_test_candidate()
        candidate_id = candidate["id"]

        response = self.client.get(
            f"{self.BASE_URL}/{candidate_id}"
        )

        self.assertEqual(response.status_code, 200)

        data = response.json()

        self.assertIsInstance(data, dict)

        self.assertEqual(data["id"], candidate_id)

        self.assertEqual(
            data["full_name"],
            candidate["full_name"]
        )

        print("\nCandidate successfully retrieved via API!")

    # ==========================================================
    # GET NONEXISTENT CANDIDATE
    # ==========================================================

    def test_get_nonexistent_candidate(self):

        candidate_id = uuid4()

        response = self.client.get(
            f"{self.BASE_URL}/{candidate_id}"
        )

        self.assertEqual(response.status_code, 404)

        data = response.json()

        self.assertEqual(
            data["detail"],
            "Candidate not found"
        )

        print("\nNonexistent candidate handled correctly!")

    # ==========================================================
    # GET CANDIDATE WITH INVALID UUID
    # ==========================================================

    def test_get_invalid_candidate_id(self):

        invalid_id = "12345"

        response = self.client.get(
            f"{self.BASE_URL}/{invalid_id}"
        )

        self.assert_validation_error(
            response,
            ["path", "candidate_id"],
            "uuid_parsing"
        )

        print("\nInvalid candidate UUID rejected!")

    # ==========================================================
    # REGISTER VALID CANDIDATE
    # ==========================================================

    def test_register_candidate(self):

        candidate_data = self.get_candidate_payload(
            full_name="Candidate Two",
            age=25,
            city_commune="Gran Sid",
            talent_category="Chante"
        )

        response = self.post_candidate(candidate_data)

        self.assertEqual(response.status_code, 201)

        data = response.json()

        self.assertIsInstance(data, dict)
        self.assertIn("id", data)

        # Verify that the ID is a valid UUID
        self.assertIsInstance(UUID(data["id"]), UUID)

        # Verify all submitted fields
        for field, expected_value in candidate_data.items():

            self.assertEqual(
                data[field],
                expected_value
            )

        print("\nCandidate successfully registered!")

    # ==========================================================
    # REGISTER UNDERAGE CANDIDATE
    # ==========================================================

    def test_register_underage_candidate(self):

        candidate_data = self.get_candidate_payload(age=11)

        response = self.post_candidate(candidate_data)

        self.assert_validation_error(
            response,
            ["body", "age"],
            "greater_than_equal"
        )

        print("\nCandidate rejected: below minimum age!")

    # ==========================================================
    # REGISTER OVERAGE CANDIDATE
    # ==========================================================

    def test_register_overage_candidate(self):

        candidate_data = self.get_candidate_payload(age=26)

        response = self.post_candidate(candidate_data)

        self.assert_validation_error(
            response,
            ["body", "age"],
            "less_than_equal"
        )

        print("\nCandidate rejected: above maximum age!")

    # ==========================================================
    # REGISTER CANDIDATE WITH INVALID TALENT CATEGORY
    # ==========================================================

    def test_register_invalid_talent_category(self):

        candidate_data = self.get_candidate_payload(
            talent_category="Invalid Category"
        )

        response = self.post_candidate(candidate_data)

        self.assert_validation_error(
            response,
            ["body", "talent_category"],
            "enum"
        )

        print("\nInvalid talent category rejected!")

    # ==========================================================
    # REGISTER CANDIDATE WITH MISSING REQUIRED FIELD
    # ==========================================================

    def test_register_missing_required_field(self):

        candidate_data = self.get_candidate_payload()

        del candidate_data["full_name"]

        response = self.post_candidate(candidate_data)

        self.assert_validation_error(
            response,
            ["body", "full_name"],
            "missing"
        )

        print("\nMissing required field correctly rejected!")

    # ==========================================================
    # REGISTER CANDIDATE WITH INVALID AGE TYPE
    # ==========================================================

    def test_register_invalid_age_type(self):

        candidate_data = self.get_candidate_payload(
            age="nineteen"
        )

        response = self.post_candidate(candidate_data)

        self.assert_validation_error(
            response,
            ["body", "age"],
            "int_parsing"
        )

        print("\nInvalid candidate age type rejected!")

    # ==========================================================
    # MINIMUM AND MAXIMUM AGE TESTING
    # ==========================================================

    def test_register_age_boundaries(self):

        for age in [12, 25]:

            with self.subTest(age=age):

                candidate = self.create_test_candidate(
                    age=age
                )

                self.assertEqual(
                    candidate["age"],
                    age
                )

                print(f"\nValid boundary age accepted: {age}")

    # ==========================================================
    # UPDATE EXISTING CANDIDATE
    # ==========================================================

    def test_update_candidate(self):

        candidate = self.create_test_candidate()
        candidate_id = candidate["id"]

        update_data = {
            "full_name": "Updated HPOP Candidate",
            "city_commune": "Jacmel"
        }

        response = self.client.patch(
            f"{self.BASE_URL}/{candidate_id}",
            json=update_data
        )

        self.assertEqual(response.status_code, 200)

        data = response.json()

        self.assertIsInstance(data, dict)

        # Verify updated and unchanged fields
        expected_data = {
            **candidate,
            **update_data
        }

        for field, expected_value in expected_data.items():

            self.assertEqual(
                data[field],
                expected_value
            )

        # Verify changes were persisted
        retrieved = self.client.get(
            f"{self.BASE_URL}/{candidate_id}"
        )

        self.assertEqual(retrieved.status_code, 200)

        retrieved_data = retrieved.json()

        for field, expected_value in update_data.items():

            self.assertEqual(
                retrieved_data[field],
                expected_value
            )

        print("\nCandidate successfully updated!")

    # ==========================================================
    # UPDATE NONEXISTENT CANDIDATE
    # ==========================================================

    def test_update_nonexistent_candidate(self):

        candidate_id = uuid4()

        update_data = {
            "city_commune": "Jacmel"
        }

        response = self.client.patch(
            f"{self.BASE_URL}/{candidate_id}",
            json=update_data
        )

        self.assertEqual(response.status_code, 404)

        data = response.json()

        self.assertEqual(
            data["detail"],
            "Candidate not found"
        )

        print("\nNonexistent candidate update rejected!")

    # ==========================================================
    # UPDATE WITH EMPTY PAYLOAD
    # ==========================================================

    def test_update_empty_payload(self):

        candidate = self.create_test_candidate()
        candidate_id = candidate["id"]

        response = self.client.patch(
            f"{self.BASE_URL}/{candidate_id}",
            json={}
        )

        self.assertEqual(response.status_code, 400)

        data = response.json()

        self.assertEqual(
            data["detail"],
            "No update data provided"
        )

        print("\nEmpty update payload rejected!")

    # ==========================================================
    # UPDATE WITH INVALID AGE
    # ==========================================================

    def test_update_invalid_age(self):

        candidate = self.create_test_candidate()
        candidate_id = candidate["id"]

        validation_cases = [
            (11, "greater_than_equal"),
            (26, "less_than_equal")
        ]

        for invalid_age, error_type in validation_cases:

            with self.subTest(age=invalid_age):

                response = self.client.patch(
                    f"{self.BASE_URL}/{candidate_id}",
                    json={"age": invalid_age}
                )

                self.assert_validation_error(
                    response,
                    ["body", "age"],
                    error_type
                )

        print("\nInvalid candidate age updates rejected!")

    # ==========================================================
    # UPDATE WITH INVALID TALENT CATEGORY
    # ==========================================================

    def test_update_invalid_talent_category(self):

        candidate = self.create_test_candidate()
        candidate_id = candidate["id"]

        response = self.client.patch(
            f"{self.BASE_URL}/{candidate_id}",
            json={
                "talent_category": "Invalid Category"
            }
        )

        self.assert_validation_error(
            response,
            ["body", "talent_category"],
            "enum"
        )

        print("\nInvalid talent category update rejected!")

    # ==========================================================
    # UPDATE WITH INVALID UUID
    # ==========================================================

    def test_update_invalid_uuid(self):

        invalid_id = "12345"

        response = self.client.patch(
            f"{self.BASE_URL}/{invalid_id}",
            json={
                "city_commune": "Jacmel"
            }
        )

        self.assert_validation_error(
            response,
            ["path", "candidate_id"],
            "uuid_parsing"
        )

        print("\nUpdate with invalid UUID rejected!")


# ==============================================================
# TEST EXECUTION
# ==============================================================

if __name__ == "__main__":
    unittest.main(verbosity=2)