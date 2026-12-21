import unittest
from fastapi.testclient import TestClient
from main import app


class CandidateAPITestCase(unittest.TestCase):

    def setUp(self):
        self.client = TestClient(app)

    def test_get_candidates(self):

        # Send the GET request
        response = self.client.get("/api/v1/candidates")

        # Verify the HTTP status code
        self.assertEqual(response.status_code, 200)

        # Paste the JSON response and verify its type
        data = response.json()
        self.assertIsInstance(data, list)

        # Verify the structure of each candidate
        for candidate in data:
            self.assertIn("id", candidate)
            self.assertIn("full_name", candidate)

        print(f"\nTotal candidates returned: {len(data)}")