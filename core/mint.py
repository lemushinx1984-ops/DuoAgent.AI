import time

from config.settings import settings
from core.baw import BawCommandBuilder
from core.chain import BscReader
from core.preview import PreviewChecker
from core.report import ReportBuilder
from core.txinfo import TX_HASH_PATTERN

FINAL_MARKERS = ("THÀNH CÔNG", "THẤT BẠI")


def console_confirm(summary: str) -> bool:
    print(summary)
    try:
        answer = input("Gõ YES (viết hoa) để mint thật, gõ gì khác để hủy: ")
    except (EOFError, KeyboardInterrupt):
        return False
    return answer.strip() == "YES"


class MintFlow:
    """Trình tự mint an toàn. Chỉ gửi giao dịch sau khi người dùng gõ YES."""

    def __init__(
        self,
        explorer,
        simulator,
        runner,
        tx_reader,
        permissions,
        confirm=console_confirm,
        sleep=time.sleep,
        wallet: str | None = None,
        attempts: int = 6,
        wait: int = 5,
        nft=None,
    ):
        self._explorer = explorer
        self._simulator = simulator
        self._runner = runner
        self._tx = tx_reader
        self._permissions = permissions
        self._confirm = confirm
        self._sleep = sleep
        self._wallet = wallet
        self._attempts = attempts
        self._wait = wait
        self._nft = nft

    @staticmethod
    def _stop(reason: str, **extra) -> dict:
        result = {"ket_qua": "DỪNG", "ly_do": reason}
        result.update(extra)
        return result

    def _lookup(self, tx_hash: str) -> dict:
        reader = getattr(self._tx, "details", None) or self._tx.status
        return reader(tx_hash)

    def _watch(self, tx_hash: str) -> dict:
        status = {}
        for i in range(self._attempts):
            try:
                status = self._lookup(tx_hash)
            except RuntimeError:
                return {"trang_thai": "Chưa kiểm tra được, hãy dùng /tx_status."}
            if any(m in status.get("trang_thai", "") for m in FINAL_MARKERS):
                break
            if i < self._attempts - 1:
                self._sleep(self._wait)
        return status

    def _project(self, contract: str):
        if self._nft is None:
            return None, None
        try:
            info = self._nft.get_info(contract)
        except Exception:
            return None, None
        return info.get("name"), info.get("symbol")

    @staticmethod
    def _predicted_id(preview, wallet: str):
        body = preview.get("data") if isinstance(preview, dict) else None
        sim = body.get("simulationResult") if isinstance(body, dict) else None
        changes = sim.get("balanceChanges") if isinstance(sim, dict) else None
        for change in changes or []:
            if not isinstance(change, dict):
                continue
            owner = change.get("owner")
            token_id = change.get("tokenId")
            amount = change.get("change")
            if (
                isinstance(owner, str)
                and owner.lower() == wallet.lower()
                and isinstance(amount, (int, float))
                and not isinstance(amount, bool)
                and amount > 0
                and isinstance(token_id, str)
                and token_id.startswith("0x")
            ):
                try:
                    return int(token_id, 16)
                except ValueError:
                    return None
        return None

    def run(self, contract: str, function: str, value_wei: int, *args) -> dict:
        wallet_raw = self._wallet or settings.wallet_address
        if not wallet_raw:
            raise ValueError("Chưa cấu hình WALLET_ADDRESS.")
        wallet = BscReader.validate_address(wallet_raw)
        contract_addr = BscReader.validate_address(contract)

        abi = self._explorer.get_abi(contract_addr)

        plan = self._simulator.simulate(
            contract_addr, abi, function, list(args), wallet, value_wei
        )
        if not plan.get("ok"):
            reason = plan.get("giai_thich") or plan.get("ly_do") or "không rõ"
            return self._stop(f"Mô phỏng thất bại: {reason}")

        calldata = BawCommandBuilder.encode_calldata(abi, function, list(args))
        cmd = BawCommandBuilder.preview_command(
            contract_addr, wallet, value_wei, calldata
        )
        preview = self._runner.run_preview(cmd)

        verdict = PreviewChecker().check(
            preview, wallet, contract_addr, calldata[:10], expect_receive=True
        )
        if verdict["ket_luan"] != "AN TOÀN":
            return self._stop(verdict["ly_do"], ket_luan=verdict["ket_luan"])

        body = preview.get("data") if isinstance(preview, dict) else None
        request_id = body.get("requestId") if isinstance(body, dict) else None
        if not isinstance(request_id, str):
            return self._stop("Preview không có requestId.")

        name, symbol = self._project(contract_addr)
        summary = ReportBuilder.preview(
            contract_addr,
            wallet,
            value_wei,
            plan,
            preview,
            verdict,
            name=name,
            symbol=symbol,
            now_ms=int(time.time() * 1000),
        )

        if not self._permissions.is_allowed("execute"):
            return {
                "ket_qua": "CHƯA GỬI",
                "ly_do": "Quyền execute đang tắt (chế độ thử), chưa gửi gì.",
                "kiem_tra": "AN TOÀN",
                "nhan_duoc": verdict["nhan_duoc"],
                "bao_cao": summary,
            }

        if not self._confirm(summary):
            return {"ket_qua": "ĐÃ HỦY", "ly_do": "Bạn không xác nhận YES."}

        sent = self._runner.run_execute(request_id)
        if sent.get("success") is not True:
            error = sent.get("error")
            message = error.get("message") if isinstance(error, dict) else None
            return {"ket_qua": "THẤT BẠI", "ly_do": message or "không rõ"}

        data = sent.get("data")
        tx_hash = data.get("txHash") if isinstance(data, dict) else None
        if not isinstance(tx_hash, str) or not TX_HASH_PATTERN.match(tx_hash):
            return {
                "ket_qua": "ĐÃ GỬI",
                "ghi_chu": "Không đọc được txHash, hãy kiểm tra trên BscScan.",
            }

        status = dict(self._watch(tx_hash))
        status.setdefault("tx_hash", tx_hash)
        report = ReportBuilder.result(
            status,
            contract_addr,
            wallet,
            value_wei,
            predicted_id=self._predicted_id(preview, wallet),
            name=name,
        )

        result = {
            "ket_qua": "ĐÃ GỬI",
            "tx_hash": tx_hash,
            "trang_thai": status.get("trang_thai", "không rõ"),
            "nft_chuyen": status.get("nft_chuyen", "chưa thấy"),
            "so_xac_nhan": status.get("so_xac_nhan", "chưa có"),
            "bao_cao": report,
        }
        return result
