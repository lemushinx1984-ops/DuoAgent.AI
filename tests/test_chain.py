import unittest

from web3 import Web3

from core.chain import BscReader


class TestBscReader(unittest.TestCase):
    def setUp(self):
        self.reader = BscReader("http://127.0.0.1:9")

    def test_valid_address_is_checksummed(self):
        lower = "0xbb4cdb9cbd36b01bd1cbaebf2de08d9173bc095c"
        result = BscReader.validate_address(lower)
        self.assertEqual(result, Web3.to_checksum_address(lower))
        self.assertEqual(result.lower(), lower)

    def test_zero_address_is_valid(self):
        zero = "0x" + "0" * 40
        self.assertEqual(BscReader.validate_address(zero), zero)

    def test_rejects_garbage(self):
        with self.assertRaises(ValueError):
            BscReader.validate_address("khong-phai-dia-chi")

    def test_rejects_short_address(self):
        with self.assertRaises(ValueError):
            BscReader.validate_address("0x1234")

    def test_rejects_non_string(self):
        with self.assertRaises(ValueError):
            BscReader.validate_address(12345)

    def test_not_connected_returns_false(self):
        self.assertFalse(self.reader.is_connected())

    def test_balance_rejects_bad_address(self):
        with self.assertRaises(ValueError):
            self.reader.get_bnb_balance("abc")


if __name__ == "__main__":
    unittest.main()
