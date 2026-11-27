import re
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


class TestConfirmCommand(unittest.TestCase):
    def setUp(self):
        self.agent = DuoAgent()
        self.agent.memory.close()
        self.agent.memory = MemoryStorage(":memory:")

    def tearDown(self):
        self.agent.memory.close()

    def get_code(self):
        with patch.object(self.agent.explorer, "get_abi", return_value=[]):
            with patch.object(
                self.agent.simulator, "simulate", return_value=dict(GOOD)
            ):
                result = self.agent.ask(CMD)
        return re.search(r"ma_xac_nhan: ([0-9A-F]{6})", result).group(1)

    def test_blocked_when_execute_is_off(self):
        code = self.get_code()
        self.assertFalse(self.agent.permissions.is_allowed("execute"))
        answer = self.agent.ask(f"/confirm {code}")
        self.assertTrue(answer.startswith("Lỗi"))

    def test_blocked_confirm_keeps_code(self):
        code = self.get_code()
        self.agent.ask(f"/confirm {code}")
        self.assertEqual(len(self.agent.gate._pending), 1)

    def test_granted_confirm_does_not_sign(self):
        code = self.get_code()
        self.agent.permissions.grant("execute")
        answer = self.agent.ask(f"/confirm {code}")
        self.assertIn("CHƯA ký", answer)
        self.assertIn("CHƯA gửi", answer)

    def test_code_is_single_use(self):
        code = self.get_code()
        self.agent.permissions.grant("execute")
        self.agent.ask(f"/confirm {code}")
        again = self.agent.ask(f"/confirm {code}")
        self.assertTrue(again.startswith("Lỗi"))

    def test_wrong_code_returns_error_text(self):
        self.get_code()
        self.agent.permissions.grant("execute")
        answer = self.agent.ask("/confirm SAI123")
        self.assertTrue(answer.startswith("Lỗi"))

    def test_codes_are_never_all_digits(self):
        plan = dict(GOOD)
        for _ in range(300):
            code = self.agent.gate.prepare(CONTRACT, plan)["ma_xac_nhan"]
            self.assertFalse(code.isdigit())


if __name__ == "__main__":
    unittest.main()
