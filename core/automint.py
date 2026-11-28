from config.settings import settings
from core.chain import BscReader
from core.finder import MintFinder

SIMULATABLE = ("free", "payable")
MANUAL_NOTES = {
    "signature_or_proof": "cần chữ ký hoặc proof (có thể là mint quest hay whitelist)",
    "needs_input": "cần tham số riêng, chưa tự chạy",
}


class AutoMint:
    """Dán hợp đồng là chạy: tìm hàm mint, mô phỏng giá trị 0, rồi giao cho MintFlow.

    Không tự gửi giao dịch. Quyền gửi do MintFlow và permissions quyết định.
    """

    def __init__(self, explorer, simulator, mint_flow, wallet: str | None = None):
        self._explorer = explorer
        self._simulator = simulator
        self._flow = mint_flow
        self._wallet = wallet

    @staticmethod
    def _stop(reason: str, **extra) -> dict:
        result = {"ket_qua": "DỪNG", "ly_do": reason}
        result.update(extra)
        return result

    def run(self, contract: str, function: str | None = None) -> dict:
        wallet_raw = self._wallet or settings.wallet_address
        if not wallet_raw:
            raise ValueError("Chưa cấu hình WALLET_ADDRESS.")
        wallet = BscReader.validate_address(wallet_raw)
        contract_addr = BscReader.validate_address(contract)

        abi = self._explorer.get_abi(contract_addr)
        candidates = MintFinder.find_candidates(abi)
        if function:
            candidates = [c for c in candidates if c["ham"] == function]
        if not candidates:
            return self._stop("Không thấy hàm mint hoặc claim nào phù hợp.")

        notes = []
        passed = []
        for c in candidates:
            if c["kieu"] not in SIMULATABLE:
                notes.append(f"{c['chu_ky']}: {MANUAL_NOTES[c['kieu']]}")
                continue
            try:
                plan = self._simulator.simulate(
                    contract_addr, abi, c["ham"], c["tham_so_mac_dinh"], wallet, 0
                )
            except ValueError as exc:
                notes.append(f"{c['chu_ky']}: {exc}")
                continue
            if plan.get("ok"):
                passed.append(c)
                notes.append(f"{c['chu_ky']}: mô phỏng OK")
            else:
                reason = plan.get("giai_thich") or plan.get("ly_do") or "không rõ"
                notes.append(f"{c['chu_ky']}: {reason}")

        summary = "; ".join(notes)

        if not passed:
            return self._stop(
                "Chưa có hàm nào mô phỏng thành công với giá trị 0. "
                "Nếu là mint trả phí, hãy dùng /mint với đúng giá_wei từ trang dự án.",
                ung_vien=summary,
            )

        if len(passed) > 1:
            names = ", ".join(c["ham"] for c in passed)
            return self._stop(
                f"Có nhiều hàm dùng được ({names}), hãy chỉ định một hàm.",
                ung_vien=summary,
            )

        chosen = passed[0]
        out = dict(
            self._flow.run(contract_addr, chosen["ham"], 0, *chosen["tham_so_mac_dinh"])
        )
        out["ham_da_chon"] = chosen["chu_ky"]
        out["ung_vien"] = summary
        return out
