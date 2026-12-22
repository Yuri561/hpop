import unittest

from config.config import settings
from models import Application, Base, Candidate, CandidateMedia, Payment


class ModelsMetadataTestCase(unittest.TestCase):
    def test_all_expected_tables_registered(self):
        schema = settings.database_schema
        expected = {
            f"{schema}.candidates",
            f"{schema}.applications",
            f"{schema}.candidate_media",
            f"{schema}.payments",
        }
        self.assertTrue(expected.issubset(set(Base.metadata.tables.keys())))
        self.assertIs(Candidate.__table__, Base.metadata.tables[f"{schema}.candidates"])
        self.assertIs(Application.__table__, Base.metadata.tables[f"{schema}.applications"])
        self.assertIs(
            CandidateMedia.__table__, Base.metadata.tables[f"{schema}.candidate_media"]
        )
        self.assertIs(Payment.__table__, Base.metadata.tables[f"{schema}.payments"])

    def test_foreign_keys_and_indexes_exist(self):
        schema = settings.database_schema
        apps_table = Base.metadata.tables[f"{schema}.applications"]
        media_table = Base.metadata.tables[f"{schema}.candidate_media"]
        payments_table = Base.metadata.tables[f"{schema}.payments"]

        app_fk_targets = {
            f"{fk.column.table.fullname}.{fk.column.name}" for fk in apps_table.foreign_keys
        }
        self.assertIn(f"{schema}.candidates.id", app_fk_targets)
        self.assertIn("ix_applications_owner_id", {idx.name for idx in apps_table.indexes})

        media_fk_targets = {
            f"{fk.column.table.fullname}.{fk.column.name}" for fk in media_table.foreign_keys
        }
        self.assertIn(f"{schema}.applications.id", media_fk_targets)
        self.assertIn(
            "ix_candidate_media_app_status_created",
            {idx.name for idx in media_table.indexes},
        )
        self.assertTrue(media_table.c.storage_key.unique)

        payment_fk_targets = {
            f"{fk.column.table.fullname}.{fk.column.name}"
            for fk in payments_table.foreign_keys
        }
        self.assertIn(f"{schema}.applications.id", payment_fk_targets)
        self.assertIn(
            "ix_payments_app_status_created",
            {idx.name for idx in payments_table.indexes},
        )
        self.assertTrue(payments_table.c.order_id.unique)
        self.assertTrue(payments_table.c.idempotency_key.unique)
