import unittest

from core.abi import AbiAnalyzer

ABI = [
    {
        "type": "function",
        "name": "mint",
        "stateMutability": "payable",
        "inputs": [{"name": "count", "type": "uint256"}],
        "outputs": [],
    },
    {
        "type": "function",
        "name": "setMintPaused",
        "stateMutability": "nonpayable",
        "inputs": [{"name": "paused", "type": "bool"}],
        "outputs": [],
    },
    {
        "type": "function",
        "name": "totalMinted",
        "stateMutability": "view",
        "inputs": [],
        "outputs": [{"name": "", "type": "uint256"}],
    },
    {
        "type": "function",
        "name": "mintedBy",
        "stateMutability": "view",
        "inputs": [{"name": "who", "type": "address"}],
        "outputs": [{"name": "", "type": "uint256"}],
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
        "name": "freeClaimed",
        "stateMutability": "view",
        "inputs": [],
        "outputs": [{"name": "", "type": "uint256"}],
    },
]


class TestAbiSplit(unittest.TestCase):
    def setUp(self):
        self.abi = AbiAnalyzer(ABI)

    def test_find_write_only_returns_write_functions(self):
        self.assertEqual(
            self.abi.find_write("mint"), ["mint(uint256)", "setMintPaused(bool)"]
        )

    def test_find_read_only_returns_read_functions(self):
        self.assertEqual(
            self.abi.find_read("mint"), ["totalMinted()", "mintedBy(address)"]
        )

    def test_find_still_returns_both(self):
        self.assertEqual(len(self.abi.find("mint")), 4)

    def test_summary_mint_and_claim_are_write_only(self):
        s = self.abi.summary()
        self.assertEqual(s["ham_mint"], ["mint(uint256)", "setMintPaused(bool)"])
        self.assertEqual(s["ham_claim"], ["claimFree(uint256)"])

    def test_summary_related_read_functions(self):
        s = self.abi.summary()
        self.assertEqual(
            s["ham_doc_mint_claim"],
            ["totalMinted()", "mintedBy(address)", "freeClaimed()"],
        )

    def test_no_match_returns_empty(self):
        self.assertEqual(self.abi.find_write("khong_co"), [])
        self.assertEqual(self.abi.find_read("khong_co"), [])


if __name__ == "__main__":
    unittest.main()
