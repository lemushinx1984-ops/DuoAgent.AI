import time

from core.chain import BscReader

MIN_INTERVAL = 60


class MintWatcher:
    """Canh mint: mô phỏng định kỳ, dừng khi mô phỏng thành công.

    Không bao giờ ký hay gửi giao dịch.
    """

    def __init__(
        self,
        explorer,
        simulator,
        wallet: str,
        sleep=time.sleep,
        interval: int = 600,
        max_checks: int = 144,
        on_check=None,
    ):
        if not isinstance(interval, int) or interval < MIN_INTERVAL:
            raise ValueError(f"interval phải là số nguyên từ {MIN_INTERVAL} giây trở lên.")
        if not isinstance(max_checks, int) or max_checks < 1:
            raise ValueError("max_checks phải là số nguyên từ 1 trở lên.")

        self._explorer = explorer
        self._simulator = simulator
        self._wallet = wallet
        self._sleep = sleep
        self._interval = interval
        self._max_checks = max_checks
        self._on_check = on_check

    def watch(self, contract: str, function: str, value_wei: int = 0, *args) -> dict:
        wallet = BscReader.validate_address(self._wallet)
        contract_addr = BscReader.validate_address(contract)
        abi = self._explorer.get_abi(contract_addr)

        last_reason = None
        for i in range(self._max_checks):
            checks = i + 1
            plan = self._simulator.simulate(
                contract_addr, abi, function, list(args), wallet, value_wei
            )

            if self._on_check:
                self._on_check(checks, plan)

            if plan.get("ok"):
                return {
                    "ket_qua": "MINT ĐÃ MỞ",
                    "so_lan_kiem_tra": checks,
                    "gas_du_kien": plan.get("gas_du_kien"),
                    "ghi_chu": "Chưa gửi gì. Muốn mint thì chạy chế độ --live.",
                }

            last_reason = plan.get("giai_thich") or plan.get("ly_do") or "không rõ"
            if i < self._max_checks - 1:
                self._sleep(self._interval)

        result = {
            "ket_qua": "HẾT LƯỢT CANH",
            "so_lan_kiem_tra": self._max_checks,
            "ly_do_cuoi": last_reason,
        }
        return result
