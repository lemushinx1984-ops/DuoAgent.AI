import os
import unittest

from core.preview import PreviewChecker

OWNER = "0xb85658e029A9a4c89511Dda4C71c511Af328A28F"
OTHER = "0x" + "2" * 40
CONTRACT = "0x69b0B5756671680766d232eb4b0f39a34BE5d852"
SELECTOR = "0x8ab53447"


def make_preview():
    return {
        "success": True,
        "data": {
            "requestId": "XXX",
            "parsedTx": {
                "transactionType": "ContractInteraction",
                "action": SELECTOR,
                "contractAddress": CONTRACT,
            },
            "simulationResult": {
                "balanceChanges": [
                    {
                        "contractAddress": CONTRACT,
                        "change": 1,
                        "owner": OWNER.lower(),
                        "tokenType": "Erc721",
                        "tokenId": "0x1",
                    }
                ],
                "simulationErrorDetail": None,
                "authorityChanges": [],
                "allowanceChanges": [],
            },
            "risks": {"addresses": {}, "riskDetails": [], "riskBehaviors": []},
        },
    }


class TestUnsafePreview(unittest.TestCase):
    def setUp(self):
        self.checker = PreviewChecker()

    def run_check(self, preview):
        return self.checker.check(preview, OWNER, CONTRACT, SELECTOR)

    def assert_unsafe(self, preview, text):
        result = self.run_check(preview)
        self.assertEqual(result["ket_luan"], "KHÔNG AN TOÀN")
        self.assertIn(text, result["ly_do"])

    def test_failed_preview_reports_reason(self):
        failed = {
            "success": False,
            "error": {
                "code": 351805,
                "name": "SERVICE_ERROR",
                "message": "execution reverted: wrong price",
            },
        }
        self.assert_unsafe(failed, "wrong price")

    def test_wrong_contract(self):
        preview = make_preview()
        preview["data"]["parsedTx"]["contractAddress"] = OTHER
        self.assert_unsafe(preview, "Hợp đồng")

    def test_wrong_selector(self):
        preview = make_preview()
        preview["data"]["parsedTx"]["action"] = "0xa0712d68"
        self.assert_unsafe(preview, "Hàm")

    def test_simulation_error(self):
        preview = make_preview()
        preview["data"]["simulationResult"]["simulationErrorDetail"] = "loi"
        self.assert_unsafe(preview, "Mô phỏng báo lỗi")

    def test_authority_changes(self):
        preview = make_preview()
        preview["data"]["simulationResult"]["authorityChanges"] = [{"a": 1}]
        self.assert_unsafe(preview, "authorityChanges")

    def test_allowance_changes(self):
        preview = make_preview()
        preview["data"]["simulationResult"]["allowanceChanges"] = [{"a": 1}]
        self.assert_unsafe(preview, "allowanceChanges")

    def test_risk_details(self):
        preview = make_preview()
        preview["data"]["risks"]["riskDetails"] = [{"a": 1}]
        self.assert_unsafe(preview, "riskDetails")

    def test_risk_behaviors(self):
        preview = make_preview()
        preview["data"]["risks"]["riskBehaviors"] = [{"a": 1}]
        self.assert_unsafe(preview, "riskBehaviors")

    def test_asset_leaves_owner_wallet(self):
        preview = make_preview()
        preview["data"]["simulationResult"]["balanceChanges"] = [
            {
                "contractAddress": CONTRACT,
                "change": -1,
                "owner": OWNER.lower(),
                "tokenType": "Erc721",
                "tokenId": "0x1",
            }
        ]
        self.assert_unsafe(preview, "bị mất")

    def test_asset_goes_to_other_address(self):
        preview = make_preview()
        preview["data"]["simulationResult"]["balanceChanges"][0]["owner"] = OTHER
        self.assert_unsafe(preview, "địa chỉ khác")

    def test_nothing_received_when_expected(self):
        preview = make_preview()
        preview["data"]["simulationResult"]["balanceChanges"] = []
        self.assert_unsafe(preview, "không thấy bạn nhận".capitalize())

    def test_missing_data(self):
        self.assert_unsafe({"success": True}, "Thiếu phần data")

    def test_invalid_json_string_raises(self):
        with self.assertRaises(ValueError):
            self.checker.check("khong phai json", OWNER, CONTRACT)

    def test_non_dict_raises(self):
        with self.assertRaises(ValueError):
            self.checker.check("[1, 2]", OWNER, CONTRACT)
        with self.assertRaises(ValueError):
            self.checker.check([1, 2], OWNER, CONTRACT)

    def test_bad_owner_raises(self):
        with self.assertRaises(ValueError):
            self.checker.check(make_preview(), "abc", CONTRACT)

    def test_bad_contract_raises(self):
        with self.assertRaises(ValueError):
            self.checker.check(make_preview(), OWNER, "abc")

    def test_module_never_runs_commands(self):
        here = os.path.dirname(os.path.abspath(__file__))
        path = os.path.join(here, "..", "core", "preview.py")
        with open(path, encoding="utf-8") as f:
            source = f.read()
        for word in ("subprocess", "os.system", "os.popen", "Popen"):
            self.assertNotIn(word, source)


if __name__ == "__main__":
    unittest.main()
