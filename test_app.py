"""Run with python3 -m unittest. No database or personal credentials required."""

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from pymongo.errors import ServerSelectionTimeoutError

from app import create_app


class WorkshopTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app({"TESTING": True, "MONGODB_URI": "mongodb://localhost:27017"})
        self.app.logger.disabled = True
        self.addCleanup(setattr, self.app.logger, "disabled", False)
        self.client = self.app.test_client()
        self.storage = Mock()
        self.storage.insert_one.return_value.acknowledged = True
        mock_db = patch("app.registrations", return_value=self.storage)
        mock_db.start()
        self.addCleanup(mock_db.stop)
        self.client.get("/")
        with self.client.session_transaction() as session:
            token = session["csrf"]
        self.data = {"name": "Riya Sharma", "email": "Riya@example.com",
                     "workshop": "flask", "csrf": token}

    def post(self, **changes):
        return self.client.post("/", data={**self.data, **changes})

    def check_inline(self, response, status):
        self.assertEqual(response.status_code, status)
        self.assertNotIn("Location", response.headers)
        self.assertIn(b'role="alert"', response.data)
        self.assertIn(b"<form", response.data)

    def test_api_returns_file_as_list(self):
        result = self.client.get("/api")
        self.assertTrue(result.is_json)
        self.assertIsInstance(result.json, list)
        expected = json.loads(self.app.config["WORKSHOPS_FILE"].read_text(encoding="utf-8"))
        self.assertEqual(result.json, expected)

    def test_file_is_read_on_each_request(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "workshops.json"
            self.app.config["WORKSHOPS_FILE"] = path
            for title in ("First", "Second"):
                data = [{"id": "one", "title": title, "minutes": 30}]
                path.write_text(json.dumps(data), encoding="utf-8")
                self.assertEqual(self.client.get("/api").json, data)

    def test_broken_file_fails_gracefully(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "test.json"
            self.app.config["WORKSHOPS_FILE"] = path
            self.assertEqual(self.client.get("/api").status_code, 500)
            path.write_text("{}", encoding="utf-8")
            self.assertIn("error", self.client.get("/api").json)
            self.check_inline(self.post(), 500)
            self.storage.insert_one.assert_not_called()

    def test_form_lists_workshops(self):
        page = self.client.get("/")
        self.assertEqual(page.status_code, 200)
        self.assertIn(b"Linux Basics", page.data)
        self.assertIn(b"Flask &amp; MongoDB", page.data)

    def test_success_redirect_and_document(self):
        result = self.post()
        self.assertEqual(result.status_code, 303)
        self.assertEqual(result.headers["Location"], "/success")
        self.storage.insert_one.assert_called_once()
        saved = self.storage.insert_one.call_args.args[0]
        self.assertEqual(saved["email"], "riya@example.com")
        self.assertEqual(saved["workshop"], "flask")
        self.assertEqual(saved["name"], "Riya Sharma")
        self.assertIn("submitted_at", saved)
        self.assertNotIn("csrf", saved)
        self.assertIn(b"Data submitted successfully", self.client.get("/success").data)

    def test_direct_success_page_has_no_false_confirmation(self):
        self.assertEqual(self.client.get("/success").headers["Location"], "/")

    def test_invalid_email_keeps_form_values(self):
        result = self.post(email="bad-email")
        self.check_inline(result, 400)
        self.assertIn(b"Riya Sharma", result.data)
        self.assertIn(b"bad-email", result.data)
        self.storage.insert_one.assert_not_called()

    def test_blank_name(self):
        self.check_inline(self.post(name="  "), 400)
        self.storage.insert_one.assert_not_called()

    def test_invalid_workshop(self):
        self.check_inline(self.post(workshop="unknown"), 400)
        self.storage.insert_one.assert_not_called()

    def test_invalid_form_token(self):
        self.check_inline(self.post(csrf=""), 400)
        self.storage.insert_one.assert_not_called()

    def test_missing_configuration(self):
        self.app.config["MONGODB_URI"] = ""
        self.check_inline(self.post(), 503)
        self.storage.insert_one.assert_not_called()

    def test_database_failure_preserves_form(self):
        self.storage.insert_one.side_effect = ServerSelectionTimeoutError("private driver details")
        response = self.post()
        self.check_inline(response, 503)
        self.assertNotIn(b"private driver details", response.data)
        self.assertIn(b"Riya Sharma", response.data)

    def test_unacknowledged_insert(self):
        self.storage.insert_one.return_value.acknowledged = False
        self.check_inline(self.post(), 503)


if __name__ == "__main__":
    unittest.main()
