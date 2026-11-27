import unittest

from core.nft import ERC721_ABI, NftReader

VALID_ADDRESS = "0xbb4cdb9cbd36b01bd1cbaebf2de08d9173bc095c"


class TestNftReader(unittest.TestCase):
    def setUp(self):
        # Cổng 9 không có dịch vụ nào, nên mọi lệnh gọi mạng đều thất bại ngay
        self.reader = NftReader("http://127.0.0.1:9")

    def test_abi_has_only_view_functions(self):
        for item in ERC721_ABI:
            self.assertEqual(item["stateMutability"], "view")

    def test_info_rejects_bad_address(self):
        with self.assertRaises(ValueError):
            self.reader.get_info("khong-phai-dia-chi")

    def test_balance_rejects_bad_contract(self):
        with self.assertRaises(ValueError):
            self.reader.balance_of("abc", VALID_ADDRESS)

    def test_balance_rejects_bad_owner(self):
        with self.assertRaises(ValueError):
            self.reader.balance_of(VALID_ADDRESS, "abc")

    def test_owner_of_rejects_negative_token(self):
        with self.assertRaises(ValueError):
            self.reader.owner_of(VALID_ADDRESS, -1)

    def test_owner_of_rejects_non_int_token(self):
        with self.assertRaises(ValueError):
            self.reader.owner_of(VALID_ADDRESS, "1")

    def test_info_when_network_down(self):
        info = self.reader.get_info(VALID_ADDRESS)
        self.assertIsNone(info["name"])
        self.assertIsNone(info["symbol"])
        self.assertIsNone(info["total_supply"])
        self.assertFalse(info["is_erc721"])


if __name__ == "__main__":
    unittest.main()
