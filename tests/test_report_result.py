import unittest

from core.report import ReportBuilder

CONTRACT = "0x3dB83C288A0C7c91B31D855dF079ACa5763aC3eF"
WALLET = "0xb85658e029A9a4c89511Dda4C71c511Af328A28F"
OTHER = "0x" + "2" * 40
TX = "0x" + "c4" * 32


def nft(token_id, to=WALLET, contract=CONTRACT):
    return {"contract": contract, "token_id": token_id, "to": to}


def make_status(**overrides):
    status = {
        "tx_hash": TX,
        "trang_thai": "THÀNH CÔNG",
        "block": 135437103,
        "so_xac_nhan": 12,
        "gas_da_dung": 143833,
        "phi_gas_bnb": "0.000009906077307308",
        "nft_list": [nft(572)],
    }
    status.update(overrides)
    return status


def build(status=None, value_wei=0, **kwargs):
    return ReportBuilder.result(
        make_status() if status is None else status,
        CONTRACT,
        WALLET,
        value_wei,
        **kwargs,
    )


class TestSuccessReport(unittest.TestCase):
    def test_full_report_matches_sample(self):
        text = build(predicted_id=570, name="DeadGrid", metadata="item-shield")
        lines = text.splitlines()
        self.assertEqual(lines[0], "ĐÃ MINT THÀNH CÔNG")
        expected = [
            "- Trạng thái: THÀNH CÔNG",
            "- NFT nhận được: DeadGrid #572",
            f"- Hợp đồng: {CONTRACT}",
            "- Chain: BNB Smart Chain (56)",
            f"- Ví nhận: {WALLET}",
            "- Giá trị gửi: 0 BNB",
            "- Block: 135437103",
            "- Số xác nhận: 12",
            "- Gas đã dùng: 143833",
            "- Phí gas: 0.000009906077307308 BNB",
            "- Metadata: item-shield",
            f"- BscScan: https://bscscan.com/tx/{TX}",
            "- Ghi chú: preview dự kiến token #570, nhưng token thực nhận "
            "on-chain là #572 (có mint khác chen vào).",
        ]
        for line in expected:
            self.assertIn(line, lines)

    def test_default_label_is_nft(self):
        self.assertIn("- NFT nhận được: NFT #572", build().splitlines())

    def test_no_note_when_prediction_is_right(self):
        self.assertNotIn("Ghi chú", build(predicted_id=572))

    def test_no_note_without_prediction(self):
        self.assertNotIn("Ghi chú", build())

    def test_two_tokens_are_listed(self):
        status = make_status(nft_list=[nft(1), nft(2)])
        self.assertIn(
            "- NFT nhận được: X #1, X #2", build(status, name="X").splitlines()
        )

    def test_note_lists_all_actual_tokens(self):
        status = make_status(nft_list=[nft(8), nft(9)])
        text = build(status, predicted_id=7)
        self.assertIn("token thực nhận on-chain là #8, #9", text)

    def test_paid_value_is_shown(self):
        lines = build(value_wei=200000000000000).splitlines()
        self.assertIn("- Giá trị gửi: 0.0002 BNB", lines)


class TestOtherStates(unittest.TestCase):
    def test_success_without_nft_list(self):
        status = make_status()
        del status["nft_list"]
        lines = build(status).splitlines()
        self.assertEqual(lines[0], "ĐÃ MINT THÀNH CÔNG")
        self.assertIn("- NFT nhận được: chưa thấy trong giao dịch", lines)

    def test_nft_to_other_wallet_is_not_counted(self):
        status = make_status(nft_list=[nft(572, to=OTHER)])
        self.assertIn(
            "- NFT nhận được: chưa thấy trong giao dịch", build(status).splitlines()
        )

    def test_nft_of_other_contract_is_not_counted(self):
        status = make_status(nft_list=[nft(572, contract=OTHER)])
        self.assertIn(
            "- NFT nhận được: chưa thấy trong giao dịch", build(status).splitlines()
        )

    def test_address_case_does_not_matter(self):
        status = make_status(nft_list=[nft(572, to=WALLET.lower(), contract=CONTRACT.lower())])
        self.assertIn("- NFT nhận được: NFT #572", build(status).splitlines())

    def test_pending_transaction(self):
        status = {"tx_hash": TX, "trang_thai": "Đang chờ xác nhận (chưa vào block)."}
        text = build(status)
        self.assertEqual(text.splitlines()[0], "ĐÃ GỬI, CHƯA CÓ KẾT QUẢ CUỐI")
        self.assertNotIn("NFT nhận được", text)
        self.assertIn(f"- BscScan: https://bscscan.com/tx/{TX}", text)

    def test_failed_transaction(self):
        status = make_status(trang_thai="THẤT BẠI (bị đảo ngược)", nft_list=[])
        text = build(status)
        self.assertEqual(text.splitlines()[0], "MINT THẤT BẠI")
        self.assertNotIn("NFT nhận được", text)

    def test_no_tx_hash_means_no_link(self):
        status = make_status()
        del status["tx_hash"]
        self.assertNotIn("BscScan", build(status))

    def test_missing_optional_numbers_are_omitted(self):
        status = {"trang_thai": "THÀNH CÔNG"}
        text = build(status)
        for word in ("Block", "Số xác nhận", "Gas đã dùng", "Phí gas", "Metadata"):
            self.assertNotIn(word, text)


class TestGarbageInput(unittest.TestCase):
    def test_none_status_does_not_crash(self):
        text = ReportBuilder.result(None, CONTRACT, WALLET, 0)
        self.assertEqual(text.splitlines()[0], "ĐÃ GỬI, CHƯA CÓ KẾT QUẢ CUỐI")
        self.assertIn("- Trạng thái: không rõ", text.splitlines())

    def test_bad_nft_list_items_are_skipped(self):
        status = make_status(nft_list=["x", 5, None, nft(572)])
        self.assertIn("- NFT nhận được: NFT #572", build(status).splitlines())

    def test_nft_list_not_a_list(self):
        status = make_status(nft_list="abc")
        self.assertIn(
            "- NFT nhận được: chưa thấy trong giao dịch", build(status).splitlines()
        )


if __name__ == "__main__":
    unittest.main()
