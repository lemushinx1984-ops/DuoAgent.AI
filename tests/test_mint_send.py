import os
import unittest
from unittest.mock import patch

from web3 import Web3

from core.mint import console_confirm
from mint_fakes import (
    ABI,
    CONTRACT,
    FINAL_OK,
    PENDING,
    TX_HASH,
    WALLET,
    make_flow,
)


class TestMintSend(unittest.TestCase):
    def run_flow(self, **kwargs):
        flow, parts = make_flow(**kwargs)
        return flow.run(CONTRACT, "mintFree", 0), parts

    def test_full_success(self):
        result, parts = self.run_flow()
        self.assertEqual(result["ket_qua"], "ĐÃ GỬI")
        self.assertEqual(result["tx_hash"], TX_HASH)
        self.assertEqual(result["trang_thai"], "THÀNH CÔNG")
        self.assertIn("token 4584", result["nft_chuyen"])
        self.assertEqual(parts.runner.execute_calls, ["req1"])

    def test_inputs_reach_simulator_and_explorer(self):
        result, parts = self.run_flow()
        contract = Web3.to_checksum_address(CONTRACT)
        wallet = Web3.to_checksum_address(WALLET)
        self.assertEqual(parts.explorer.calls, [contract])
        self.assertEqual(
            parts.simulator.calls[0], (contract, ABI, "mintFree", [], wallet, 0)
        )

    def test_preview_command_is_built_correctly(self):
        result, parts = self.run_flow()
        cmd = parts.runner.preview_calls[0]
        self.assertEqual(cmd[:3], ["baw", "contract-call", "preview"])
        self.assertEqual(cmd[cmd.index("--inputData") + 1], "0x8ab53447")
        self.assertEqual(cmd[cmd.index("--value") + 1], "0")

    def test_summary_shown_before_confirm(self):
        result, parts = self.run_flow()
        summary = parts.confirm.summaries[0]
        self.assertIn("mintFree()", summary)
        self.assertIn("Kiểm tra preview: AN TOÀN", summary)
        self.assertIn("Erc721 #4584", summary)

    def test_wallet_from_settings(self):
        flow, parts = make_flow(wallet=None)
        with patch("core.mint.settings.wallet_address", WALLET):
            result = flow.run(CONTRACT, "mintFree", 0)
        self.assertEqual(result["ket_qua"], "ĐÃ GỬI")

    def test_execute_failure_reported(self):
        sent = {"success": False, "error": {"message": "nonce too low"}}
        result, parts = self.run_flow(sent=sent)
        self.assertEqual(result["ket_qua"], "THẤT BẠI")
        self.assertEqual(result["ly_do"], "nonce too low")
        self.assertEqual(parts.tx.calls, 0)

    def test_missing_tx_hash(self):
        sent = {"success": True, "data": {"status": "BROADCASTED"}}
        result, parts = self.run_flow(sent=sent)
        self.assertEqual(result["ket_qua"], "ĐÃ GỬI")
        self.assertIn("ghi_chu", result)
        self.assertEqual(parts.tx.calls, 0)

    def test_watch_pending_then_final(self):
        result, parts = self.run_flow(statuses=[PENDING, FINAL_OK])
        self.assertEqual(result["trang_thai"], "THÀNH CÔNG")
        self.assertEqual(parts.tx.calls, 2)
        self.assertEqual(parts.sleep.calls, [5])

    def test_never_final_gives_up(self):
        result, parts = self.run_flow(statuses=[PENDING], attempts=3)
        self.assertIn("chờ", result["trang_thai"])
        self.assertEqual(parts.tx.calls, 3)
        self.assertEqual(parts.sleep.calls, [5, 5])

    def test_watch_error_is_reported(self):
        result, parts = self.run_flow(statuses=[RuntimeError("x")])
        self.assertEqual(result["ket_qua"], "ĐÃ GỬI")
        self.assertIn("Chưa kiểm tra", result["trang_thai"])


class TestConsoleConfirm(unittest.TestCase):
    def test_exact_yes_confirms(self):
        with patch("builtins.input", return_value="YES"):
            self.assertTrue(console_confirm("tom tat"))

    def test_yes_with_spaces_confirms(self):
        with patch("builtins.input", return_value="  YES  "):
            self.assertTrue(console_confirm("tom tat"))

    def test_anything_else_cancels(self):
        for answer in ("yes", "Yes", "y", "", "có", "YES!"):
            with patch("builtins.input", return_value=answer):
                self.assertFalse(console_confirm("tom tat"), answer)

    def test_eof_cancels(self):
        with patch("builtins.input", side_effect=EOFError):
            self.assertFalse(console_confirm("tom tat"))

    def test_keyboard_interrupt_cancels(self):
        with patch("builtins.input", side_effect=KeyboardInterrupt):
            self.assertFalse(console_confirm("tom tat"))


class TestSourceSafety(unittest.TestCase):
    def test_mint_module_never_runs_commands_itself(self):
        here = os.path.dirname(os.path.abspath(__file__))
        path = os.path.join(here, "..", "core", "mint.py")
        with open(path, encoding="utf-8") as f:
            source = f.read()
        for word in ("subprocess", "shell=True", "os.system", "os.popen", "Popen"):
            self.assertNotIn(word, source)


if __name__ == "__main__":
    unittest.main()
