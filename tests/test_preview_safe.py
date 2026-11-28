import json
import unittest

from core.preview import PreviewChecker

OWNER = "0xb85658e029A9a4c89511Dda4C71c511Af328A28F"
CONTRACT = "0x69b0B5756671680766d232eb4b0f39a34BE5d852"
SELECTOR = "0x8ab53447"
TOKEN_ID = "0x" + "0" * 60 + "11e8"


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
                "gasTokenFromData": 0,
                "balanceChanges": [
                    {
                        "contractAddress": CONTRACT,
                        "change": 1,
                        "owner": OWNER.lower(),
                        "tokenType": "Erc721",
                        "tokenId": TOKEN_ID,
                    }
                ],
                "simulationErrorDetail": None,
                "simulationCode": "000000000",
                "preCheckCode": "",
                "authorityChanges": [],
                "allowanceChanges": [],
            },
            "risks": {"addresses": {}, "riskDetails": [], "riskBehaviors": []},
            "requireConfirmation": False,
        },
    }


class TestSafePreview(unittest.TestCase):
    def setUp(self):
        self.checker = PreviewChecker()

    def test_real_preview_is_safe(self):
        result = self.checker.check(make_preview(), OWNER, CONTRACT, SELECTOR)
        self.assertEqual(result["ket_luan"], "AN TOÀN")
        self.assertEqual(result["nhan_duoc"], "Erc721 #4584")

    def test_accepts_json_string(self):
        raw = json.dumps(make_preview())
        result = self.checker.check(raw, OWNER, CONTRACT, SELECTOR)
        self.assertEqual(result["ket_luan"], "AN TOÀN")

    def test_selector_is_optional(self):
        result = self.checker.check(make_preview(), OWNER, CONTRACT)
        self.assertEqual(result["ket_luan"], "AN TOÀN")

    def test_address_case_does_not_matter(self):
        result = self.checker.check(
            make_preview(), OWNER.lower(), CONTRACT.lower(), SELECTOR.upper()
        )
        self.assertEqual(result["ket_luan"], "AN TOÀN")

    def test_no_receive_is_ok_when_not_expected(self):
        preview = make_preview()
        preview["data"]["simulationResult"]["balanceChanges"] = []
        result = self.checker.check(
            preview, OWNER, CONTRACT, SELECTOR, expect_receive=False
        )
        self.assertEqual(result["ket_luan"], "AN TOÀN")
        self.assertEqual(result["nhan_duoc"], "không có")


if __name__ == "__main__":
    unittest.main()
