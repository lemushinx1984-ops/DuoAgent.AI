import json
import unittest
from unittest.mock import MagicMock, patch

import httpx

from core.explorer import ExplorerClient

ADDRESS = "0xbb4cdb9cbd36b01bd1cbaebf2de08d9173bc095c"
FAKE_KEY = "KHOA_GIA_12345"


def fake_response(data):
    response = MagicMock()
    response.raise_for_status.return_value = None
    response.json.return_value = data
    return response


class TestExplorerClient(unittest.TestCase):
    def setUp(self):
        self.client = ExplorerClient(api_key=FAKE_KEY)

    def test_rejects_bad_address(self):
        with self.assertRaises(ValueError):
            self.client.get_abi("abc")

    def test_requires_api_key(self):
        with self.assertRaises(RuntimeError):
            ExplorerClient(api_key="").get_abi(ADDRESS)

    def test_success_returns_abi_list(self):
        abi = [{"type": "function", "name": "mint"}]
        data = {"status": "1", "message": "OK", "result": json.dumps(abi)}
        with patch("core.explorer.httpx.get", return_value=fake_response(data)):
            self.assertEqual(self.client.get_abi(ADDRESS), abi)

    def test_status_zero_raises_and_hides_key(self):
        data = {"status": "0", "message": "NOTOK", "result": f"Invalid {FAKE_KEY}"}
        with patch("core.explorer.httpx.get", return_value=fake_response(data)):
            with self.assertRaises(RuntimeError) as ctx:
                self.client.get_abi(ADDRESS)
        self.assertNotIn(FAKE_KEY, str(ctx.exception))

    def test_network_error_raises_and_hides_key(self):
        error = httpx.ConnectError(f"loi apikey={FAKE_KEY}")
        with patch("core.explorer.httpx.get", side_effect=error):
            with self.assertRaises(RuntimeError) as ctx:
                self.client.get_abi(ADDRESS)
        self.assertNotIn(FAKE_KEY, str(ctx.exception))

    def test_invalid_json_result_raises(self):
        data = {"status": "1", "message": "OK", "result": "khong phai json"}
        with patch("core.explorer.httpx.get", return_value=fake_response(data)):
            with self.assertRaises(RuntimeError):
                self.client.get_abi(ADDRESS)

    def test_non_list_result_raises(self):
        data = {"status": "1", "message": "OK", "result": json.dumps({"a": 1})}
        with patch("core.explorer.httpx.get", return_value=fake_response(data)):
            with self.assertRaises(RuntimeError):
                self.client.get_abi(ADDRESS)


if __name__ == "__main__":
    unittest.main()
