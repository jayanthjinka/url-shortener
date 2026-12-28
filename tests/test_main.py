
import os
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import psycopg
from dotenv import load_dotenv
from fastapi.testclient import TestClient

from app.database import (
    create_table,
    get_original_url,
    save_url,
)
from app.main import app, create_short_url, URLRequest


load_dotenv()

TEST_DATABASE_URL = os.getenv("TEST_DATABASE_URL")


class MockUniqueViolation(psycopg.errors.UniqueViolation):

    def __init__(self, constraint_name):
        super().__init__(
            "duplicate key value violates unique constraint"
        )
        self.constraint_name = constraint_name

    @property
    def diag(self):
        return SimpleNamespace(
            constraint_name=self.constraint_name
        )


class TestShortenEndpoint(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        if not TEST_DATABASE_URL:
            raise RuntimeError("TEST_DATABASE_URL is not configured")

        create_table(TEST_DATABASE_URL)

    def setUp(self):
        if not TEST_DATABASE_URL:
            raise RuntimeError("TEST_DATABASE_URL is not configured")
        self.database_patcher = patch(
            "app.database.DATABASE_URL",
            TEST_DATABASE_URL
        )
        self.database_patcher.start()

        connection = psycopg.connect(TEST_DATABASE_URL)

        try:
            connection.execute("DELETE FROM url_mappings")
            connection.commit()
        finally:
            connection.close()

    def tearDown(self):
        self.database_patcher.stop()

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
                    MockUniqueViolation(
                        "url_mappings_short_code_key"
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
                side_effect=MockUniqueViolation(
                    "another_constraint"
                )
            ) as mock_save:

                with self.assertRaises(psycopg.errors.UniqueViolation):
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
        save_url(
            "dbtest01",
            "https://example.com",
            TEST_DATABASE_URL
        )

        original_url = get_original_url(
            "dbtest01",
            TEST_DATABASE_URL
        )

        self.assertEqual(original_url, "https://example.com")

    def test_database_rejects_duplicate_short_code(self):
        save_url(
            "abc123",
            "https://example.com",
            TEST_DATABASE_URL
        )

        with self.assertRaises(psycopg.errors.UniqueViolation):
            save_url(
                "abc123",
                "https://example.org",
                TEST_DATABASE_URL
            )

    def test_complete_url_shortening_and_redirect_flow(self):
        original_url = "https://example.com"

        with patch(
            "app.main.generate_short_code",
            return_value="flow01"
        ):
            with patch(
                "app.main.save_url",
                side_effect=lambda code, url: save_url(
                    code,
                    url,
                    TEST_DATABASE_URL
                )
            ):
                with patch(
                    "app.main.get_original_url",
                    side_effect=lambda code: get_original_url(
                        code,
                        TEST_DATABASE_URL
                    )
                ):
                    with TestClient(
                        app,
                        follow_redirects=False
                    ) as client:

                        shorten_response = client.post(
                            "/shorten",
                            json={"url": original_url}
                        )

                        self.assertEqual(
                            shorten_response.status_code,
                            200
                        )

                        short_code = shorten_response.json()["short_code"]

                        redirect_response = client.get(
                            f"/{short_code}"
                        )

                        self.assertEqual(
                            redirect_response.status_code,
                            307
                        )

                        self.assertEqual(
                            redirect_response.headers["location"],
                            original_url
                        )

    def test_invalid_short_code_format_returns_404(self):
        with patch("app.main.get_original_url") as mock_get:
            with TestClient(app) as client:
                response = client.get("/invalid-code!")

        self.assertEqual(response.status_code, 404)
        self.assertEqual(
            response.json()["detail"],
            "Short URL not found"
        )
        mock_get.assert_not_called()


if __name__ == "__main__":
    unittest.main()
