"""Secret redaction behavior."""

import unittest

from resources.lib.util.security import redact_headers, redact_url


class SecurityTests(unittest.TestCase):
    def test_private_path_and_query_secret_are_redacted(self) -> None:
        rendered = redact_url(
            "https://example.invalid/user-token/catalog/movie/list.json?api_key=secret&skip=20"
        )
        self.assertNotIn("user-token", rendered)
        self.assertNotIn("secret", rendered)
        self.assertIn("skip=20", rendered)

    def test_sensitive_headers_are_redacted(self) -> None:
        result = redact_headers({"Authorization": "Bearer abc", "Accept": "application/json"})
        self.assertEqual(result["Authorization"], "[REDACTED]")
        self.assertEqual(result["Accept"], "application/json")
