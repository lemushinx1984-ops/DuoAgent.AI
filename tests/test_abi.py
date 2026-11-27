import json
import unittest

from core.abi import AbiAnalyzer

SAMPLE_ABI = [
    {
        "type": "function",
        "name": "mint",
        "stateMutability": "payable",
        "inputs": [{"name": "count", "type": "uint256"}],
        "outputs": [],
    },
    {
        "type": "function",
        "name": "claimFree",
        "stateMutability": "nonpayable",
        "inputs": [{"name": "nonce", "type": "uint256"}],
        "outputs": [],
    },
    {
        "type": "function",
        "name": "price",
        "stateMutability": "view",
        "inputs": [],
        "outputs": [{"name": "", "type": "uint256"}],
    },
    {
        "type": "function",
        "name": "balanceOf",
        "stateMutability": "view",
        "inputs": [{"name": "owner", "type": "address"}],
        "outputs": [{"name": "", "type": "uint256"}],
    },
    {
        "type": "event",
        "name": "Transfer",
        "inputs": [],
    },
    {"type": "constructor", "inputs": []},
]


class TestAbiAnalyzer(unittest.TestCase):
    def setUp(self):
        self.abi = AbiAnalyzer(SAMPLE_ABI)

    def test_read_functions(self):
        self.assertEqual(
            self.abi.read_functions(), ["price()", "balanceOf(address)"]
        )

    def test_write_functions(self):
        self.assertEqual(
            self.abi.write_functions(), ["mint(uint256)", "claimFree(uint256)"]
        )

    def test_payable_functions(self):
        self.assertEqual(self.abi.payable_functions(), ["mint(uint256)"])

    def test_find_is_case_insensitive(self):
        self.assertEqual(self.abi.find("MINT"), ["mint(uint256)"])
        self.assertEqual(self.abi.find("claim"), ["claimFree(uint256)"])
        self.assertEqual(self.abi.find("khong_co"), [])

    def test_events_and_constructor_ignored(self):
        self.assertEqual(self.abi.summary()["tong_ham"], 4)

    def test_summary(self):
        s = self.abi.summary()
        self.assertEqual(s["ham_doc"], 2)
        self.assertEqual(s["ham_ghi"], 2)
        self.assertEqual(s["ham_tra_tien"], ["mint(uint256)"])
        self.assertEqual(s["ham_mint"], ["mint(uint256)"])
        self.assertEqual(s["ham_claim"], ["claimFree(uint256)"])

    def test_accepts_json_string(self):
        abi = AbiAnalyzer(json.dumps(SAMPLE_ABI))
        self.assertEqual(abi.summary()["tong_ham"], 4)

    def test_old_style_abi(self):
        old = [
            {"type": "function", "name": "a", "constant": True, "inputs": []},
            {"type": "function", "name": "b", "payable": True, "inputs": []},
            {"type": "function", "name": "c", "inputs": []},
        ]
        abi = AbiAnalyzer(old)
        self.assertEqual(abi.read_functions(), ["a()"])
        self.assertEqual(abi.payable_functions(), ["b()"])
        self.assertEqual(abi.write_functions(), ["b()", "c()"])

    def test_rejects_non_list(self):
        with self.assertRaises(ValueError):
            AbiAnalyzer({"type": "function"})

    def test_rejects_bad_json(self):
        with self.assertRaises(ValueError):
            AbiAnalyzer("khong phai json")


if __name__ == "__main__":
    unittest.main()
