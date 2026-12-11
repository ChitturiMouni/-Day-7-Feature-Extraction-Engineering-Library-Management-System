import os
import tempfile
import unittest
from datetime import date
from pathlib import Path

from lms.database import Database
from lms.service import LibraryService
from lms.config import load_config
from lms.features import make_synthetic_loans, engineer_features


class LibraryTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = Database(str(Path(self.tmp.name) / "test.db"))
        self.service = LibraryService(self.db)
        self.book_id = self.service.add_book("isbn-1", "Test Book", "Writer", 1)
        self.member_id = self.service.add_member("Test Member", "test@example.com")

    def tearDown(self):
        self.tmp.cleanup()

    def test_checkout_and_return_restores_inventory(self):
        loan = self.service.checkout("isbn-1", self.member_id, 7, date(2025, 1, 1))
        self.assertEqual(self.db.get_book("isbn-1")["available_copies"], 0)
        self.service.return_book(loan, date(2025, 1, 5))
        self.assertEqual(self.db.get_book("isbn-1")["available_copies"], 1)

    def test_unavailable_book_rejected(self):
        self.service.checkout("isbn-1", self.member_id)
        with self.assertRaises(RuntimeError):
            self.service.checkout("isbn-1", self.member_id)

    def test_unknown_book_and_member_rejected(self):
        with self.assertRaises(LookupError):
            self.service.checkout("missing", self.member_id)
        with self.assertRaises(LookupError):
            self.service.checkout("isbn-1", 999)

    def test_duplicate_return_rejected(self):
        loan = self.service.checkout("isbn-1", self.member_id)
        self.service.return_book(loan)
        with self.assertRaises(ValueError):
            self.service.return_book(loan)

    def test_invalid_inputs_rejected(self):
        with self.assertRaises(ValueError):
            self.service.add_book("isbn-2", "Bad", "Writer", 0)
        with self.assertRaises(ValueError):
            self.service.add_member("No Email", "bad")
        with self.assertRaises(ValueError):
            self.service.checkout("isbn-1", self.member_id, 0)

    def test_duplicate_isbn_rejected(self):
        with self.assertRaises(ValueError):
            self.service.add_book("isbn-1", "Duplicate", "Writer", 1)


class FeatureTests(unittest.TestCase):
    def test_engineering_adds_expected_helpers(self):
        df = engineer_features(make_synthetic_loans(100, 7))
        for col in ("due_month", "is_weekend_checkout", "pages_per_loan_day",
                    "prior_loans_per_year", "page_count_x_prior_loans", "member_age_band"):
            self.assertIn(col, df.columns)
        self.assertTrue((df["late_days"] >= 0).all())

    def test_small_dataset_rejected(self):
        with self.assertRaises(ValueError):
            make_synthetic_loans(10)

    def test_missing_columns_rejected(self):
        import pandas as pd
        with self.assertRaises(ValueError):
            engineer_features(pd.DataFrame({"checkout_date": []}))


class ConfigTests(unittest.TestCase):
    def test_environment_override(self):
        old = os.environ.get("LMS_RANDOM_SEED")
        os.environ["LMS_RANDOM_SEED"] = "123"
        try:
            self.assertEqual(load_config()["random_seed"], 123)
        finally:
            if old is None:
                os.environ.pop("LMS_RANDOM_SEED", None)
            else:
                os.environ["LMS_RANDOM_SEED"] = old


if __name__ == "__main__":
    unittest.main()
