import unittest
from types import SimpleNamespace

from mint_fakes import CONTRACT, FINAL_OK, TX_HASH, WALLET, make_flow


def status_with_nft(token_id):
    status = dict(FINAL_OK)
    status["nft_list"] = [{"contract": CONTRACT, "token_id": token_id, "to": WALLET}]
    return status


class TestMintReports(unittest.TestCase):
    def run_flow(self, **kwargs):
        flow, parts = make_flow(**kwargs)
        return flow, parts, flow.run(CONTRACT, "mintFree", 0)

    def test_dry_run_returns_preview_report(self):
        flow, parts, result = self.run_flow(execute=False)
        self.assertEqual(result["ket_qua"], "CHƯA GỬI")
        lines = result["bao_cao"].splitlines()
        self.assertEqual(lines[0], "BẢN XEM TRƯỚC (chưa gửi gì)")
        self.assertIn("- Hàm: mintFree()", lines)
        self.assertIn("- Giá trị gửi: 0 BNB (mint miễn phí)", lines)
        self.assertIn("- NFT dự kiến nhận: Erc721 #4584", lines)
        self.assertIn("- Kiểm tra preview: AN TOÀN", lines)
        self.assertIn("- Request ID: req1", lines)

    def test_user_sees_the_same_report_before_confirming(self):
        flow, parts, result = self.run_flow()
        shown = parts.confirm.summaries[0]
        self.assertEqual(shown.splitlines()[0], "BẢN XEM TRƯỚC (chưa gửi gì)")
        self.assertIn("- Request ID: req1", shown.splitlines())

    def test_success_report_after_sending(self):
        flow, parts, result = self.run_flow(statuses=[status_with_nft(4584)])
        self.assertEqual(result["ket_qua"], "ĐÃ GỬI")
        lines = result["bao_cao"].splitlines()
        self.assertEqual(lines[0], "ĐÃ MINT THÀNH CÔNG")
        self.assertIn("- NFT nhận được: NFT #4584", lines)
        self.assertIn(f"- BscScan: https://bscscan.com/tx/{TX_HASH}", lines)
        self.assertNotIn("Ghi chú", result["bao_cao"])

    def test_note_when_token_differs_from_preview(self):
        flow, parts, result = self.run_flow(statuses=[status_with_nft(4590)])
        report = result["bao_cao"]
        self.assertIn("preview dự kiến token #4584", report)
        self.assertIn("token thực nhận on-chain là #4590", report)

    def test_project_name_is_used_when_available(self):
        flow, parts = make_flow(statuses=[status_with_nft(4584)])
        flow._nft = SimpleNamespace(
            get_info=lambda address: {"name": "ARKYN", "symbol": "ARK"}
        )
        result = flow.run(CONTRACT, "mintFree", 0)
        self.assertIn("- Dự án: ARKYN (ARK)", parts.confirm.summaries[0].splitlines())
        self.assertIn("- NFT nhận được: ARKYN #4584", result["bao_cao"].splitlines())

    def test_nft_reader_failure_is_ignored(self):
        def broken(address):
            raise RuntimeError("loi")

        flow, parts = make_flow(execute=False)
        flow._nft = SimpleNamespace(get_info=broken)
        result = flow.run(CONTRACT, "mintFree", 0)
        self.assertEqual(result["ket_qua"], "CHƯA GỬI")
        self.assertNotIn("Dự án", result["bao_cao"])


if __name__ == "__main__":
    unittest.main()
