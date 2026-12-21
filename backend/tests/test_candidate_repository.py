# ==========================================================
# AVAILABLE TEST COMMANDS
# ==========================================================

# Create a single candidate:
# python -m unittest tests.test_candidate_repository.TestCreateCandidate -v

# Create multiple candidates:
# python -m unittest tests.test_candidate_repository.TestCreateMultipleCandidates -v

# Retrieve candidate by ID:
# python -m unittest tests.test_candidate_repository.TestGetCandidate -v

# Retrieve all candidates:
# python -m unittest tests.test_candidate_repository.TestGetAllCandidate -v

# Run all repository tests:
# python -m unittest tests.test_candidate_repository -v

# Update candidate
# python -m unittest tests.test_candidate_repository.TestUpdateCandidate -v

# Delete Candidate
# python -m unittest tests.test_candidate_repository.TestDeleteCandidate -v
# ==========================================================
# IMPORTS
# ==========================================================

import unittest
from uuid import UUID, uuid4

from database.database import get_supabase
from repositories.candidate_repository import CandidateRepository
from schemas.candidate_schema import CandidateCreate, CandidateUpdate


# ==========================================================
# SHARED REPOSITORY SETUP
# ==========================================================

class CandidateRepositoryTestCase(unittest.TestCase):

    def setUp(self):
        self.db = get_supabase()
        self.repository = CandidateRepository(self.db)


# ==========================================================
# CREATE SINGLE CANDIDATE
# ==========================================================

class TestCreateCandidate(CandidateRepositoryTestCase):

    def test_create_candidate(self):

        candidate = CandidateCreate(
            full_name="HPOP Test Candidate",
            age=19,
            gender=None,
            city_commune="Saint-Marc",
            talent_category="Rap",
            talent_description="Testing repository"
        )

        result = self.repository.create_candidate(candidate)

        self.assertIsNotNone(result)
        self.assertIn("id", result)
        self.assertEqual(result["full_name"], candidate.full_name)
        self.assertEqual(result["age"], candidate.age)
        self.assertEqual(result["city_commune"], candidate.city_commune)

        print("\nCandidate successfully created!")
        print(result)


# ==========================================================
# CREATE MULTIPLE CANDIDATES
# ==========================================================

class TestCreateMultipleCandidates(CandidateRepositoryTestCase):

    def test_create_multiple_candidates(self):

        created_candidates = []

        for i in range(3):

            candidate = CandidateCreate(
                full_name=f"HPOP Test Candidate {i + 1}",
                age=19,
                gender=None,
                city_commune="Saint-Marc",
                talent_category="Rap",
                talent_description="Integration test"
            )

            result = self.repository.create_candidate(candidate)

            self.assertIsNotNone(result)
            self.assertIn("id", result)
            self.assertEqual(result["full_name"], candidate.full_name)

            created_candidates.append(result)

        self.assertEqual(len(created_candidates), 3)
        candidate_ids = {
            candidate["id"]
            for candidate in created_candidates
        }
        self.assertEqual(len(candidate_ids), 3)
        print(f"\nSuccessfully created {len(created_candidates)} candidates!")

        for candidate in created_candidates:
            print(candidate)


# ==========================================================
# GET ALL CANDIDATES
# ==========================================================

class TestGetAllCandidate(CandidateRepositoryTestCase):

    def test_get_all_candidates(self):
        result = self.repository.get_all_candidates()
        self.assertIsInstance(result, list)
        for candidate in result:
            self.assertIn("id", candidate)
            self.assertIn("full_name", candidate)

        print(f"\nTotal candidates returned: {len(result)}")

        for candidate in result:
            print(candidate)


# ==========================================================
# GET CANDIDATE BY ID
# ==========================================================

class TestGetCandidate(CandidateRepositoryTestCase):

    def test_get_existing_candidate(self):

        candidate_id = UUID(
            "fab7068e-e679-41a4-8e70-6d36ff4e2223"
        )

        result = self.repository.get_candidate_by_id(candidate_id)

        self.assertIsNotNone(result)
        self.assertEqual(result["id"], str(candidate_id))

        print("\nCandidate successfully retrieved!")
        print(result)

    def test_get_nonexistent_candidate(self):

        candidate_id = uuid4()

        result = self.repository.get_candidate_by_id(candidate_id)

        self.assertIsNone(result)

        print("\nNonexistent candidate handled correctly!")

# ==========================================================
# update candidate 
# ==========================================================
class TestUpdateCandidate(CandidateRepositoryTestCase):

    def test_update_candidate(self):

        candidate_id = UUID(
            "fab7068e-e679-41a4-8e70-6d36ff4e2223"
        )

        updated_candidate = CandidateUpdate(
            city_commune="Jacmel",
            full_name="testingY1"
        )

        result = self.repository.update_candidate(
            candidate_id,
            updated_candidate
        )

        self.assertIsNotNone(result)
        self.assertEqual(result["city_commune"], "Jacmel")
        self.assertEqual(result["full_name"], "testingY1")

        print("\nCandidate successfully updated!")
        print(result)


# ==========================================================
# TEST DELETE CANDIDATE
# ==========================================================

class TestDeleteCandidate(CandidateRepositoryTestCase):

    def test_delete_candidate(self):
        # ARRANGE
        candidate = CandidateCreate(
            full_name="Temporary Delete Candidate",
            age=19,
            city_commune="Saint-Marc",
            talent_category="Rap",
            talent_description="Testing candidate deletion"
        )
        result = self.repository.create_candidate(candidate)
        candidate_id = UUID(result["id"])
        # ACT
        deleted = self.repository.delete_candidate(candidate_id)
        # ASSERT
        self.assertTrue(deleted)
        retrieved_candidate = self.repository.get_candidate_by_id(
            candidate_id
        )
        self.assertIsNone(retrieved_candidate)

        print("\nCandidate successfully deleted!")
        print(f"Deleted candidate ID: {candidate_id}")
# ==========================================================
# TEST EXECUTION
# ==========================================================

if __name__ == "__main__":
    unittest.main(verbosity=2)