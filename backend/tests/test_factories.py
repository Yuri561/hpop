import unittest

from database.factories import (
    build_application,
    build_candidate,
    build_candidate_media,
    build_payment,
    make_faker,
)
from database.seeders import SeederSafetyError, seed_dev_data
from enums.enums import TalentCategory
from enums.media_enums import MediaKind


class FakeSession:
    def __init__(self):
        self.added = []
        self.flushed = 0
        self.committed = False

    def add_all(self, items):
        self.added.extend(items)

    def flush(self):
        self.flushed += 1

    def commit(self):
        self.committed = True


class FactoriesAndSeederTestCase(unittest.TestCase):
    def test_faker_factories_are_deterministic_and_valid(self):
        f1 = make_faker(seed=123)
        f2 = make_faker(seed=123)

        c1 = build_candidate(f1)
        c2 = build_candidate(f2)
        self.assertEqual(c1.full_name, c2.full_name)
        self.assertTrue(c1.full_name.startswith("[DEMO] "))
        self.assertTrue(12 <= c1.age <= 25)
        self.assertIn(c1.talent_category, {item.value for item in TalentCategory})

        app = build_application(c1.id, fake=f1)
        self.assertEqual(app.candidate_id, c1.id)
        self.assertEqual(app.competition_year, 2027)

        photo = build_candidate_media(app.id, fake=f1, kind=MediaKind.PHOTO)
        self.assertTrue(photo.storage_key.startswith(f"applications/{app.id}/photo/"))
        self.assertEqual(len(photo.sha256_checksum), 64)

        minor_payment = build_payment(app.id, age=14, fake=f1)
        adult_payment = build_payment(app.id, age=22, fake=f1)
        self.assertEqual(minor_payment.amount, 250)
        self.assertEqual(adult_payment.amount, 500)
        self.assertEqual(minor_payment.currency, "HTG")

    def test_seeder_refuses_without_opt_in(self):
        session = FakeSession()
        with self.assertRaises(SeederSafetyError):
            seed_dev_data(session, count=2, allow_seed=False)
        self.assertFalse(session.committed)
        self.assertEqual(len(session.added), 0)

    def test_seeder_populates_synthetic_graph(self):
        session = FakeSession()
        summary = seed_dev_data(session, count=3, seed=7, allow_seed=True)
        self.assertTrue(session.committed)
        self.assertEqual(
            summary,
            {"candidates": 3, "applications": 3, "media": 6, "payments": 3},
        )
        self.assertEqual(len(session.added), 15)
