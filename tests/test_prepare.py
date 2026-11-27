import unittest
from unittest.mock import patch

from core.agent import DuoAgent
from core.storage import MemoryStorage

CONTRACT = "0xbb4cdb9cbd36b01bd1cbaebf2de08d9173bc095c"
SENDER = "0x" + "1" * 40
CMD = f"/prepare {CONTRACT} mint {SENDER} 1000000000000000 1"

GOOD = {
    "ok": True,
    "ham": "mint(uint256)",
    "tu_vi": SENDER,
    "gia_tri_wei": 10**15,
    "gas_du_kien": 50000,
    "phi_gas_bnb": "0.00015",
}
BAD = {
    "ok": False,
    "ham": "mint(uint256)",
    "tu_vi": SENDER,
    "gia_tri_wei": 10**15,
    "ly_do": "insufficient funds",
}


class TestPrepare(unittest.TestCase):
    def setUp(self):
        self.agent = DuoAgent()
        self.agent.memory.close()
        self.agent.memory = MemoryStorage(":memory:")

    def tearDown(self):
        self.agent.memory.close()

    def run_prepare(self, plan):
        with patch.object(self.agent.explorer, "get_abi", return_value=[]):
            with patch.object(
                self.agent.simulator, "simulate", return_value=dict(plan)
            ):
                return self.agent.ask(CMD)

    def test_success_returns_code_and_summary(self):
        result = self.run_prepare(GOOD)
        self.assertRegex(result, r"ma_xac_nhan: [0-9A-F]{6}")
        self.assertIn("mint(uint256)", result)
        self.assertIn("0.001 BNB", result)

    def test_failed_simulation_gives_no_code(self):
        result = self.run_prepare(BAD)
        self.assertNotIn("ma_xac_nhan", result)
        self.assertIn("ghi_chu", result)
        self.assertEqual(len(self.agent.gate._pending), 0)

    def test_bad_address_returns_error_text(self):
        result = self.agent.ask(f"/prepare abc mint {SENDER} 0 1")
        self.assertTrue(result.startswith("Lỗi"))


if __name__ == "__main__":
    unittest.main()
