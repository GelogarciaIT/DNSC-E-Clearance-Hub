
import unittest
from unittest.mock import patch
from urllib.error import HTTPError, URLError
from io import BytesIO

from importers.registrar_client import (
    fetch_registrar_students,
    RegistrarAPIError
)


class RegistrarClientTestCase(unittest.TestCase):

    def setUp(self):
        self.api_key = patch(
            "importers.registrar_client.REGISTRAR_API_KEY",
            "test-api-key"
        )
        self.api_key.start()
        self.addCleanup(self.api_key.stop)

    @patch("importers.registrar_client.urlopen")
    def test_handles_http_4xx_without_retry(self, mock_urlopen):

        error = HTTPError(
            "http://test",
            400,
            "Bad Request",
            {},
            None
        )

        mock_urlopen.side_effect = error

        with self.assertRaises(RegistrarAPIError) as context:
            fetch_registrar_students()

        self.assertIn("HTTP 400", str(context.exception))
        self.assertEqual(mock_urlopen.call_count, 1)

    @patch("importers.registrar_client.time.sleep")
    @patch("importers.registrar_client.urlopen")
    def test_handles_http_5xx_after_retries(
        self,
        mock_urlopen,
        mock_sleep
    ):

        error = HTTPError(
            "http://test",
            500,
            "Internal Server Error",
            {},
            None
        )

        mock_urlopen.side_effect = error

        with self.assertRaises(RegistrarAPIError) as context:
            fetch_registrar_students()

        self.assertIn("HTTP 500", str(context.exception))
        self.assertEqual(mock_urlopen.call_count, 4)
        self.assertEqual(mock_sleep.call_count, 3)

    @patch("importers.registrar_client.urlopen")
    def test_handles_timeout(self, mock_urlopen):

        mock_urlopen.side_effect = TimeoutError()

        with self.assertRaises(RegistrarAPIError) as context:
            fetch_registrar_students()

        self.assertIn("timed out", str(context.exception))

    @patch("importers.registrar_client.urlopen")
    def test_handles_timeout_inside_url_error(self, mock_urlopen):

        mock_urlopen.side_effect = URLError(TimeoutError())

        with self.assertRaises(RegistrarAPIError) as context:
            fetch_registrar_students()

        self.assertIn("timed out", str(context.exception))

    @patch("importers.registrar_client.urlopen")
    def test_rejects_invalid_json(self, mock_urlopen):

        response = BytesIO(b"not valid json")
        mock_urlopen.return_value.__enter__.return_value = response

        with self.assertRaises(RegistrarAPIError) as context:
            fetch_registrar_students()

        self.assertIn("invalid JSON", str(context.exception))

    @patch("importers.registrar_client.urlopen")
    def test_rejects_non_dictionary_json(self, mock_urlopen):

        response = BytesIO(b'["unexpected", "list"]')
        mock_urlopen.return_value.__enter__.return_value = response

        with self.assertRaises(RegistrarAPIError) as context:
            fetch_registrar_students()

        self.assertIn("response structure", str(context.exception))


if __name__ == "__main__":
    unittest.main()
