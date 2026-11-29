import unittest

from core.report import ReportBuilder

CONTRACT = "0x69b0B5756671680766d232eb4b0f39a34BE5d852"
WALLET = "0xb85658e029A9a4c89511Dda4C71c511Af328A28F"
OTHER = "0x" + "2" * 40
NOW = 1_000_000

PLAN = {
    "ok": True,
    "ham": "mintFree()",
    "tu_vi": WALLET,
    "gia_tri_wei": 0,
    "gas_du_kien": 133794,
    "phi_gas_bnb": "0.0000066897",
}
VERDICT = {"ket_luan": "AN TOÀN", "nhan_duoc": "Erc721 #4584"}


def change(amount=1, owner=None, token_id="0x11e8"):
    return {
        "contractAddress": CONTRACT,
        "change": amount,
        "owner": owner or WALLET.lower(),
        "tokenType": "Erc721",
        "tokenId": token_id,
    }


def make_preview(
    changes=None,
    allowance=None,
    authority=None,
    details=None,
    behaviors=None,
    request_id="req1",
    expires=None,
):
    body = {
        "simulationResult": {
            "balanceChanges": [change()] if changes is None else changes,
            "allowanceChanges": allowance or [],
            "authorityChanges": authority or [],
            "simulationErrorDetail": None,
        },
        "risks": {
            "riskDetails": details or [],
            "riskBehaviors": behaviors or [],
        },
    }
    if request_id is not None:
        body["requestId"] = request_id
    if expires is not None:
        body["expiresAt"] = expires
    return {"success": True, "data": body}


def build(value_wei=0, preview=None, **kwargs):
    return ReportBuilder.preview(
        CONTRACT,
        WALLET,
        value_wei,
        PLAN,
        preview or make_preview(),
        VERDICT,
        **kwargs,
    )


class TestFreeMintPreview(unittest.TestCase):
    def test_full_report_matches_sample(self):
        text = build(
            preview=make_preview(expires=NOW + 300_000),
            name="ARKYN",
            symbol="ARKYN",
            now_ms=NOW,
        )
        lines = text.splitlines()
        self.assertEqual(lines[0], "BẢN XEM TRƯỚC (chưa gửi gì)")
        expected = [
            "- Chain: BNB Smart Chain (56)",
            f"- Hợp đồng: {CONTRACT}",
            "- Dự án: ARKYN (ARKYN)",
            "- Hàm: mintFree()",
            f"- Từ ví: {WALLET}",
            "- Giá trị gửi: 0 BNB (mint miễn phí)",
            "- NFT dự kiến nhận: Erc721 #4584",
            "- balanceChanges: nhận 1 Erc721 #4584",
            "- allowanceChanges: không có",
            "- authorityChanges: không có",
            "- Cảnh báo rủi ro: không có",
            "- Chi phí: chỉ gồm gas (khoảng 0.0000066897 BNB), không trả phí mint",
            "- Gas dự kiến: 133794",
            "- Kiểm tra preview: AN TOÀN",
            "- Request ID: req1 (hết hạn sau khoảng 300 giây)",
        ]
        for line in expected:
            self.assertIn(line, lines)

    def test_no_project_line_without_name_or_symbol(self):
        text = build()
        self.assertNotIn("Dự án", text)

    def test_only_name_given(self):
        self.assertIn("- Dự án: ARKYN (?)", build(name="ARKYN").splitlines())

    def test_only_symbol_given(self):
        self.assertIn("- Dự án: ? (ARK)", build(symbol="ARK").splitlines())


class TestPaidMintPreview(unittest.TestCase):
    def test_paid_mint_lines(self):
        lines = build(value_wei=200000000000000).splitlines()
        self.assertIn("- Giá trị gửi: 0.0002 BNB (mint trả phí)", lines)
        self.assertIn(
            "- Chi phí: phí mint 0.0002 BNB + gas (khoảng 0.0000066897 BNB)", lines
        )

    def test_one_bnb(self):
        self.assertIn("- Giá trị gửi: 1 BNB (mint trả phí)", build(10**18).splitlines())

    def test_invalid_value_shows_question_mark(self):
        self.assertIn("- Giá trị gửi: ? BNB (mint trả phí)", build("abc").splitlines())


class TestWarnings(unittest.TestCase):
    def test_allowance_and_authority_changes_flagged(self):
        lines = build(
            preview=make_preview(allowance=[{"a": 1}], authority=[{"a": 1}, {"b": 2}])
        ).splitlines()
        self.assertIn("- allowanceChanges: CÓ (1 mục)", lines)
        self.assertIn("- authorityChanges: CÓ (2 mục)", lines)

    def test_risks_are_counted(self):
        lines = build(
            preview=make_preview(details=[{"a": 1}], behaviors=[{"b": 1}, {"c": 2}])
        ).splitlines()
        self.assertIn("- Cảnh báo rủi ro: CÓ (3 mục)", lines)

    def test_loss_of_own_asset_flagged(self):
        lines = build(preview=make_preview(changes=[change(amount=-1)])).splitlines()
        self.assertIn("- balanceChanges: MẤT 1 Erc721 #4584", lines)

    def test_asset_to_other_address_flagged(self):
        lines = build(preview=make_preview(changes=[change(owner=OTHER)])).splitlines()
        self.assertIn(
            "- balanceChanges: đi tới địa chỉ khác: Erc721 #4584", lines
        )

    def test_no_balance_changes(self):
        lines = build(preview=make_preview(changes=[])).splitlines()
        self.assertIn("- balanceChanges: không có", lines)

    def test_zero_and_bad_changes_are_skipped(self):
        changes = [change(amount=0), change(amount=True), change(amount="1"), "x"]
        lines = build(preview=make_preview(changes=changes)).splitlines()
        self.assertIn("- balanceChanges: không có", lines)

    def test_two_changes_joined(self):
        changes = [change(token_id="0x1"), change(token_id="0x2")]
        lines = build(preview=make_preview(changes=changes)).splitlines()
        self.assertIn(
            "- balanceChanges: nhận 1 Erc721 #1; nhận 1 Erc721 #2", lines
        )


class TestRequestId(unittest.TestCase):
    def test_without_now_has_no_expiry_text(self):
        lines = build(preview=make_preview(expires=NOW + 300_000)).splitlines()
        self.assertIn("- Request ID: req1", lines)

    def test_expired_shows_zero_seconds(self):
        lines = build(
            preview=make_preview(expires=NOW - 5000), now_ms=NOW
        ).splitlines()
        self.assertIn("- Request ID: req1 (hết hạn sau khoảng 0 giây)", lines)

    def test_missing_request_id_has_no_line(self):
        self.assertNotIn("Request ID", build(preview=make_preview(request_id=None)))

    def test_bool_expiry_ignored(self):
        lines = build(
            preview=make_preview(expires=True), now_ms=NOW
        ).splitlines()
        self.assertIn("- Request ID: req1", lines)


class TestGarbageInput(unittest.TestCase):
    def test_none_inputs_do_not_crash(self):
        text = ReportBuilder.preview(CONTRACT, WALLET, 0, None, None, None)
        lines = text.splitlines()
        self.assertIn("- Hàm: ?", lines)
        self.assertIn("- NFT dự kiến nhận: không rõ", lines)
        self.assertIn("- balanceChanges: không có", lines)
        self.assertIn("- Gas dự kiến: không rõ", lines)
        self.assertIn("- Kiểm tra preview: không rõ", lines)
        self.assertNotIn("Request ID", text)

    def test_wrong_types_do_not_crash(self):
        preview = {"data": {"simulationResult": "x", "risks": 5, "requestId": 7}}
        text = ReportBuilder.preview(CONTRACT, WALLET, 0, [], preview, "x")
        self.assertIn("- Cảnh báo rủi ro: không có", text.splitlines())
        self.assertNotIn("Request ID", text)


if __name__ == "__main__":
    unittest.main()
