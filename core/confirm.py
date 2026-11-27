import secrets
import time
from decimal import Decimal

from core.chain import BscReader


class ConfirmationGate:
    """Cổng xác nhận trước khi ký giao dịch.

    Chỉ lập bản tóm tắt và kiểm tra mã xác nhận.
    Không giữ khóa, không ký, không gửi giao dịch.
    """

    def __init__(self, ttl_seconds: int = 120, clock=time.monotonic):
        self._ttl = ttl_seconds
        self._clock = clock
        self._pending: dict[str, dict] = {}

    @staticmethod
    def summarize(contract: str, plan: dict) -> str:
        bnb = Decimal(plan["gia_tri_wei"]) / Decimal(10**18)
        lines = [
            f"Hợp đồng: {contract}",
            f"Hàm: {plan['ham']}",
            f"Từ ví: {plan['tu_vi']}",
            f"Gửi kèm: {bnb:f} BNB",
            f"Gas dự kiến: {plan.get('gas_du_kien', 'không rõ')}",
            f"Phí gas ước tính: {plan.get('phi_gas_bnb', 'không rõ')} BNB",
        ]
        return "\n".join(lines)

    def _purge(self) -> None:
        now = self._clock()
        self._pending = {
            code: entry
            for code, entry in self._pending.items()
            if entry["expires"] > now
        }

    def prepare(self, contract: str, plan: dict) -> dict:
        checksum = BscReader.validate_address(contract)

        if not isinstance(plan, dict) or plan.get("ok") is not True:
            raise ValueError("Chỉ xác nhận được giao dịch đã mô phỏng thành công.")

        for key in ("ham", "tu_vi", "gia_tri_wei"):
            if key not in plan:
                raise ValueError(f"Bản mô phỏng thiếu mục '{key}'.")

        value = plan["gia_tri_wei"]
        if not isinstance(value, int) or value < 0:
            raise ValueError("gia_tri_wei phải là số nguyên không âm.")

        self._purge()
        code = secrets.token_hex(3).upper()
        while code in self._pending or code.isdigit():
            code = secrets.token_hex(3).upper()

        self._pending[code] = {
            "contract": checksum,
            "plan": dict(plan),
            "expires": self._clock() + self._ttl,
        }

        return {
            "ma_xac_nhan": code,
            "het_han_sau_giay": self._ttl,
            "tom_tat": self.summarize(checksum, plan),
        }

    def confirm(self, code) -> dict:
        self._purge()
        if not isinstance(code, str):
            raise ValueError("Mã xác nhận sai hoặc đã hết hạn.")

        entry = self._pending.pop(code.strip().upper(), None)
        if entry is None:
            raise ValueError("Mã xác nhận sai hoặc đã hết hạn.")

        return {"contract": entry["contract"], "plan": entry["plan"]}
