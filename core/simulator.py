import re
from decimal import Decimal

from web3 import Web3

from config.settings import settings
from core.chain import BscReader

READ_MUTABILITY = ("view", "pure")


class TxSimulator:
    """Mô phỏng giao dịch bằng eth_call và estimate_gas.

    Không giữ khóa, không ký, không gửi giao dịch.
    """

    def __init__(self, rpc_url: str | None = None):
        url = rpc_url or settings.bsc_rpc_url
        self._w3 = Web3(
            Web3.HTTPProvider(url, request_kwargs={"timeout": settings.rpc_timeout})
        )

    @staticmethod
    def _mutability(fn: dict) -> str:
        if "stateMutability" in fn:
            return fn["stateMutability"]
        if fn.get("constant"):
            return "view"
        return "payable" if fn.get("payable") else "nonpayable"

    @staticmethod
    def _signature(fn: dict) -> str:
        types = ",".join(i.get("type", "?") for i in fn.get("inputs", []))
        return f"{fn.get('name', '?')}({types})"

    @staticmethod
    def _revert_reason(raw: str) -> str | None:
        match = re.search(
            r"execution reverted:\s*(.+?)(?::\s*0x[0-9a-fA-F]{8,}|\s*['\")]|$)",
            raw,
        )
        if match:
            reason = match.group(1).strip()
            return reason or None
        return None

    @staticmethod
    def _explain(raw: str) -> str:
        lowered = raw.lower()
        match = re.search(r"have (\d+) want (\d+)", raw)
        if "insufficient funds" in lowered and match:
            have = Web3.from_wei(int(match.group(1)), "ether")
            want = Web3.from_wei(int(match.group(2)), "ether")
            return (
                f"Thiếu BNB: ví có {have:f}, cần ít nhất {want:f} "
                "(gồm giá trị gửi kèm và phí gas)."
            )
        if "insufficient funds" in lowered:
            return "Thiếu BNB để trả giá trị gửi kèm và phí gas."
        if "execution reverted" in lowered:
            reason = TxSimulator._revert_reason(raw)
            if reason:
                return f"Hợp đồng từ chối giao dịch: {reason}."
            return "Hợp đồng từ chối giao dịch (điều kiện chưa thỏa)."
        return "Mô phỏng thất bại, xem chi tiết ở mục ly_do."

    def _pick_function(self, abi: list, function: str, arg_count: int) -> dict:
        matches = [
            item
            for item in abi
            if isinstance(item, dict)
            and item.get("type") == "function"
            and item.get("name") == function
            and len(item.get("inputs", [])) == arg_count
        ]
        if not matches:
            raise ValueError(
                f"Không tìm thấy hàm '{function}' với {arg_count} tham số trong ABI."
            )
        if len(matches) > 1:
            raise ValueError(f"Hàm '{function}' bị trùng tên, cần chọn rõ hơn.")
        return matches[0]

    def simulate(
        self,
        contract: str,
        abi: list,
        function: str,
        args: list,
        sender: str,
        value_wei: int = 0,
    ) -> dict:
        contract_addr = BscReader.validate_address(contract)
        sender_addr = BscReader.validate_address(sender)

        if not isinstance(value_wei, int) or value_wei < 0:
            raise ValueError("value_wei phải là số nguyên không âm.")

        fn_abi = self._pick_function(abi, function, len(args))
        mutability = self._mutability(fn_abi)

        if mutability in READ_MUTABILITY:
            raise ValueError("Đây là hàm chỉ đọc, không cần mô phỏng giao dịch.")
        if value_wei > 0 and mutability != "payable":
            raise ValueError("Hàm này không nhận tiền, không thể kèm giá trị BNB.")

        result = {
            "ham": self._signature(fn_abi),
            "tu_vi": sender_addr,
            "gia_tri_wei": value_wei,
        }

        try:
            c = self._w3.eth.contract(address=contract_addr, abi=abi)
            fn = c.get_function_by_signature(self._signature(fn_abi))(*args)
            tx = {"from": sender_addr, "value": value_wei}

            fn.call(tx)
            gas = fn.estimate_gas(tx)
        except Exception as exc:
            raw = str(exc).strip().replace("\n", " ")
            result.update(
                {
                    "ok": False,
                    "giai_thich": self._explain(raw),
                    "ly_do": f"{type(exc).__name__}: {raw[:300]}",
                }
            )
            return result

        result.update({"ok": True, "gas_du_kien": gas})

        try:
            gas_price = self._w3.eth.gas_price
            cost = Web3.from_wei(gas * gas_price, "ether")
            result["phi_gas_bnb"] = str(Decimal(str(cost)))
        except Exception:
            result["phi_gas_bnb"] = "không lấy được"

        return result
