import re

from web3 import Web3

from config.settings import settings
from core.chain import BscReader

READ_MUTABILITY = ("view", "pure")
INT_PATTERN = re.compile(r"^-?\d+$")


class ViewCaller:
    """Gọi hàm chỉ-đọc (view/pure) của hợp đồng. Không ký, không gửi giao dịch."""

    def __init__(self, explorer, rpc_url: str | None = None):
        self._explorer = explorer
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
    def _convert(arg, typ: str):
        if typ == "address":
            return BscReader.validate_address(arg)

        if typ.startswith("uint") or typ.startswith("int"):
            if isinstance(arg, bool):
                raise ValueError(f"Tham số kiểu {typ} phải là số.")
            if isinstance(arg, int):
                number = arg
            elif isinstance(arg, str) and INT_PATTERN.match(arg):
                number = int(arg)
            elif isinstance(arg, str) and re.match(r"^0x[0-9a-fA-F]+$", arg):
                number = int(arg, 16)
            else:
                raise ValueError(f"Tham số kiểu {typ} phải là số.")
            if typ.startswith("uint") and number < 0:
                raise ValueError(f"Tham số kiểu {typ} không được âm.")
            return number

        if typ == "bool":
            if isinstance(arg, bool):
                return arg
            text = str(arg).strip().lower()
            if text in ("true", "1"):
                return True
            if text in ("false", "0"):
                return False
            raise ValueError("Tham số kiểu bool phải là true hoặc false.")

        if typ == "bytes32":
            if isinstance(arg, (bytes, bytearray)) and len(arg) == 32:
                return bytes(arg)
            if isinstance(arg, str) and re.match(r"^0x[0-9a-fA-F]{64}$", arg):
                return bytes.fromhex(arg[2:])
            raise ValueError("Tham số kiểu bytes32 phải là 0x và 64 ký tự hex.")

        if typ == "string":
            return str(arg)

        raise ValueError(f"Chưa hỗ trợ kiểu tham số: {typ}")

    @staticmethod
    def _format(value):
        if isinstance(value, (bytes, bytearray)):
            return "0x" + bytes(value).hex()
        if isinstance(value, (list, tuple)):
            return [ViewCaller._format(v) for v in value]
        return value

    def _pick(self, abi: list, function: str, arg_count: int) -> dict:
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
                f"Không tìm thấy hàm '{function}' với {arg_count} tham số."
            )
        if len(matches) > 1:
            raise ValueError(f"Hàm '{function}' bị trùng tên, cần chọn rõ hơn.")
        return matches[0]

    def call(self, contract: str, function: str, *args) -> dict:
        contract_addr = BscReader.validate_address(contract)
        abi = self._explorer.get_abi(contract_addr)

        fn_abi = self._pick(abi, function, len(args))
        signature = self._signature(fn_abi)

        if self._mutability(fn_abi) not in READ_MUTABILITY:
            raise ValueError(
                "Hàm này ghi dữ liệu, không phải hàm đọc. "
                "Hãy dùng /simulate để thử giao dịch."
            )

        types = [i.get("type", "") for i in fn_abi.get("inputs", [])]
        values = [self._convert(a, t) for a, t in zip(args, types)]

        try:
            c = self._w3.eth.contract(address=contract_addr, abi=abi)
            raw = c.get_function_by_signature(signature)(*values).call()
        except Exception as exc:
            detail = str(exc).strip().replace("\n", " ")[:200]
            raise RuntimeError(
                f"Không đọc được dữ liệu ({type(exc).__name__}): {detail}"
            ) from None

        result = {"ham": signature, "ket_qua": self._format(raw)}
        return result
