import unittest
from unittest.mock import patch

from mint_fakes import CONTRACT, good_preview, make_flow


class TestMintStops(unittest.TestCase):
    def run_flow(self, **kwargs):
        flow, parts = make_flow(**kwargs)
        return flow.run(CONTRACT, "mintFree", 0), parts

    def assert_nothing_sent(self, parts):
        self.assertEqual(parts.runner.execute_calls, [])
        self.assertEqual(parts.tx.calls, 0)

    def test_simulation_failure_stops(self):
        plan = {"ok": False, "giai_thich": "Thiếu BNB", "ly_do": "x"}
        result, parts = self.run_flow(plan=plan)
        self.assertEqual(result["ket_qua"], "DỪNG")
        self.assertIn("Thiếu BNB", result["ly_do"])
        self.assertEqual(parts.runner.preview_calls, [])
        self.assertEqual(parts.confirm.summaries, [])
        self.assert_nothing_sent(parts)

    def test_failed_preview_stops(self):
        preview = {"success": False, "error": {"message": "wrong price"}}
        result, parts = self.run_flow(preview=preview)
        self.assertEqual(result["ket_qua"], "DỪNG")
        self.assertIn("wrong price", result["ly_do"])
        self.assertEqual(parts.confirm.summaries, [])
        self.assert_nothing_sent(parts)

    def test_unsafe_preview_stops(self):
        preview = good_preview()
        preview["data"]["simulationResult"]["allowanceChanges"] = [{"a": 1}]
        result, parts = self.run_flow(preview=preview)
        self.assertEqual(result["ket_qua"], "DỪNG")
        self.assertEqual(result["ket_luan"], "KHÔNG AN TOÀN")
        self.assertEqual(parts.confirm.summaries, [])
        self.assert_nothing_sent(parts)

    def test_wrong_selector_stops(self):
        preview = good_preview()
        preview["data"]["parsedTx"]["action"] = "0xa0712d68"
        result, parts = self.run_flow(preview=preview)
        self.assertEqual(result["ket_qua"], "DỪNG")
        self.assert_nothing_sent(parts)

    def test_missing_request_id_stops(self):
        preview = good_preview()
        del preview["data"]["requestId"]
        result, parts = self.run_flow(preview=preview)
        self.assertEqual(result["ket_qua"], "DỪNG")
        self.assertIn("requestId", result["ly_do"])
        self.assert_nothing_sent(parts)

    def test_execute_permission_off_does_not_send(self):
        result, parts = self.run_flow(execute=False)
        self.assertEqual(result["ket_qua"], "CHƯA GỬI")
        self.assertEqual(result["kiem_tra"], "AN TOÀN")
        self.assertEqual(parts.confirm.summaries, [])
        self.assert_nothing_sent(parts)

    def test_user_declines(self):
        result, parts = self.run_flow(answer=False)
        self.assertEqual(result["ket_qua"], "ĐÃ HỦY")
        self.assertEqual(len(parts.confirm.summaries), 1)
        self.assert_nothing_sent(parts)


class TestMintValidation(unittest.TestCase):
    def test_missing_wallet_raises(self):
        flow, parts = make_flow(wallet=None)
        with patch("core.mint.settings.wallet_address", ""):
            with self.assertRaises(ValueError):
                flow.run(CONTRACT, "mintFree", 0)
        self.assertEqual(parts.explorer.calls, [])

    def test_bad_wallet_raises(self):
        flow, parts = make_flow(wallet="abc")
        with self.assertRaises(ValueError):
            flow.run(CONTRACT, "mintFree", 0)
        self.assertEqual(parts.explorer.calls, [])

    def test_bad_contract_raises(self):
        flow, parts = make_flow()
        with self.assertRaises(ValueError):
            flow.run("abc", "mintFree", 0)
        self.assertEqual(parts.explorer.calls, [])


if __name__ == "__main__":
    unittest.main()
