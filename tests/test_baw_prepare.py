import os
import unittest
from unittest.mock import patch

from web3 import Web3

from core.agent import DuoAgent
from core.storage import MemoryStorage

CONTRACT = "0xbb4cdb9cbd36b01bd1cbaebf2de08d9173bc095c"
SENDER = "0x" + "1" * 40
CMD = f"/baw_prepare {CONTRACT} mint {SENDER} 1000000000000000 1"

ABI = [
    {
        "type": "function",
        "name": "mint",
        "stateMutability": "payable",
        "inputs": [{"name": "count", "type": "uint256"}],
        "outputs": [],
    }
]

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


class TestBawPrepare(unittest.TestCase):
    def setUp(self):
        self.agent = DuoAgent()
        self.agent.memory.close()
        self.agent.memory = MemoryStorage(":memory:")

    def tearDown(self):
        self.agent.memory.close()

    def run_cmd(self, plan, text=CMD):
        with patch.object(self.agent.explorer, "get_abi", return_value=ABI):
            with patch.object(
                self.agent.simulator, "simulate", return_value=dict(plan)
            ):
                return self.agent.ask(text)

    def test_success_prints_preview_command(self):
        result = self.run_cmd(GOOD)
        self.assertIn("lenh_preview: baw contract-call preview", result)
        self.assertIn("--binanceChainId 56", result)
        self.assertIn(f"--from {Web3.to_checksum_address(SENDER)}", result)
        self.assertIn(f"--to {Web3.to_checksum_address(CONTRACT)}", result)
        self.assertIn("--value 1000000000000000", result)
        self.assertIn("--inputData 0xa0712d68", result)
        self.assertIn("--json", result)

    def test_success_includes_summary(self):
        result = self.run_cmd(GOOD)
        self.assertIn("mint(uint256)", result)
        self.assertIn("0.001 BNB", result)

    def test_never_prints_execute_command(self):
        result = self.run_cmd(GOOD)
        self.assertNotIn("contract-call execute", result)

    def test_failed_simulation_gives_no_command(self):
        result = self.run_cmd(BAD)
        self.assertNotIn("lenh_preview", result)
        self.assertIn("ghi_chu", result)

    def test_bad_address_returns_error_text(self):
        result = self.agent.ask(f"/baw_prepare abc mint {SENDER} 0 1")
        self.assertTrue(result.startswith("Lỗi"))

    def test_wrong_function_returns_error_text(self):
        text = f"/baw_prepare {CONTRACT} khong_co {SENDER} 0 1"
        result = self.run_cmd(GOOD, text)
        self.assertTrue(result.startswith("Lỗi"))

    def test_does_not_use_local_ai_or_memory(self):
        with patch.object(self.agent.local_ai, "generate") as mock_generate:
            self.run_cmd(GOOD)
            mock_generate.assert_not_called()
        self.assertEqual(self.agent.memory.get_recent(10), [])

    def test_agent_source_never_runs_commands(self):
        here = os.path.dirname(os.path.abspath(__file__))
        path = os.path.join(here, "..", "core", "agent.py")
        with open(path, encoding="utf-8") as f:
            source = f.read()
        for word in ("subprocess", "os.system", "os.popen", "Popen"):
            self.assertNotIn(word, source)


if __name__ == "__main__":
    unittest.main()
