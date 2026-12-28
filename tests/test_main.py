
import unittest
from unittest.mock import patch
import sqlite3
import tempfile
from pathlib import Path

from fastapi.testclient import TestClient

from app.database import get_original_url, save_url
from app.main import app, create_short_url, URLRequest


class TestShortenEndpoint(unittest.TestCase):

    def test_homepage_returns_success(self):
        with TestClient(app) as client:
            response = client.get("/")

        self.assertEqual(response.status_code, 200)
        self.assertIn("text/html", response.headers["content-type"])

    def test_retries_when_short_code_already_exists(self):
        with patch(
            "app.main.generate_short_code",
            side_effect=["taken1", "fresh1"]
        ) as mock_generate:

            with patch(
                "app.main.save_url",
                side_effect=[
                    sqlite3.IntegrityError(
                        "UNIQUE constraint failed: url_mappings.short_code"
                    ),
                    None
                ]
            ) as mock_save:

                result = create_short_url(
                    URLRequest(url="https://example.com")
                )

                self.assertEqual(result["short_code"], "fresh1")
                self.assertEqual(mock_generate.call_count, 2)
                self.assertEqual(mock_save.call_count, 2)

    def test_does_not_retry_for_other_integrity_errors(self):
        with patch(
            "app.main.generate_short_code",
            return_value="abc123"
        ) as mock_generate:

            with patch(
                "app.main.save_url",
                side_effect=sqlite3.IntegrityError(
                    "NOT NULL constraint failed: url_mappings.original_url"
                )
            ) as mock_save:

                with self.assertRaises(sqlite3.IntegrityError):
                    create_short_url(
                        URLRequest(url="https://example.com")
                    )

                mock_generate.assert_called_once()
                mock_save.assert_called_once()

    def test_missing_url_returns_422(self):
        with TestClient(app) as client:
            response = client.post("/shorten", json={})

        self.assertEqual(response.status_code, 422)
        self.assertIn("detail", response.json())

    def test_malformed_json_returns_422(self):
        with TestClient(app) as client:
            response = client.post(
                "/shorten",
                content="{invalid json",
                headers={"Content-Type": "application/json"}
            )

        self.assertEqual(response.status_code, 422)

    def test_non_string_url_returns_422(self):
        with TestClient(app) as client:
            response = client.post(
                "/shorten",
                json={"url": 12345}
            )

        self.assertEqual(response.status_code, 422)

    def test_empty_url_returns_400(self):
        with TestClient(app) as client:
            response = client.post(
                "/shorten",
                json={"url": ""}
            )

        self.assertEqual(response.status_code, 400)

    def test_whitespace_url_returns_400(self):
        with TestClient(app) as client:
            response = client.post(
                "/shorten",
                json={"url": "   "}
            )

        self.assertEqual(response.status_code, 400)

    def test_invalid_url_returns_400(self):
        with TestClient(app) as client:
            response = client.post(
                "/shorten",
                json={"url": "not-a-valid-url"}
            )

        self.assertEqual(response.status_code, 400)

    def test_unsupported_url_scheme_returns_400(self):
        with TestClient(app) as client:
            response = client.post(
                "/shorten",
                json={"url": "ftp://example.com"}
            )

        self.assertEqual(response.status_code, 400)

    def test_unknown_short_code_returns_404(self):
        with TestClient(app) as client:
            response = client.get("/unknown1")

        self.assertEqual(response.status_code, 404)
        self.assertEqual(
            response.json()["detail"],
            "Short URL not found"
        )

    def test_successful_url_shortening(self):
        with patch(
            "app.main.generate_short_code",
            return_value="abc123"
        ):
            with patch("app.main.save_url") as mock_save:
                with TestClient(app) as client:
                    response = client.post(
                        "/shorten",
                        json={"url": "https://example.com"}
                    )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json()["short_code"],
            "abc123"
        )
        mock_save.assert_called_once_with(
            "abc123",
            "https://example.com"
        )

    def test_successful_redirect(self):
        with patch(
            "app.main.get_original_url",
            return_value="https://example.com"
        ):
            with TestClient(
                app,
                follow_redirects=False
            ) as client:
                response = client.get("/abc123")

        self.assertEqual(response.status_code, 307)
        self.assertEqual(
            response.headers["location"],
            "https://example.com"
        )

    def test_url_is_saved_in_database(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            test_db = Path(temp_dir) / "test.db"

            with patch("app.database.DATABASE_PATH", test_db):
                with TestClient(app) as client:
                    response = client.post(
                        "/shorten",
                        json={"url": "https://example.com"}
                    )

                    short_code = response.json()["short_code"]

                    original_url = get_original_url(short_code)

            self.assertEqual(response.status_code, 200)
            self.assertEqual(original_url, "https://example.com")

    def test_database_rejects_duplicate_short_code(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            test_db = Path(temp_dir) / "test.db"

            with patch("app.database.DATABASE_PATH", test_db):
                with TestClient(app):
                    save_url("abc123", "https://example.com")

                    with self.assertRaises(sqlite3.IntegrityError):
                        save_url("abc123", "https://example.org")

    def test_complete_url_shortening_and_redirect_flow(self):
        original_url = "https://example.com"

        with tempfile.TemporaryDirectory() as temp_dir:
            test_db = Path(temp_dir) / "test.db"

            with patch("app.database.DATABASE_PATH", test_db):
                with TestClient(
                    app,
                    follow_redirects=False
                ) as client:

                    shorten_response = client.post(
                        "/shorten",
                        json={"url": original_url}
                    )

                    self.assertEqual(shorten_response.status_code, 200)

                    short_code = shorten_response.json()["short_code"]

                    redirect_response = client.get(
                        f"/{short_code}"
                    )

                    self.assertEqual(redirect_response.status_code, 307)
                    self.assertEqual(
                        redirect_response.headers["location"],
                        original_url
                    )


if __name__ == "__main__":
    unittest.main()
