import re
import shlex

from eth_abi import encode
from web3 import Web3

from core.chain import BscReader

REQUEST_ID_PATTERN = re.compile(r"^[A-Za-z0-9_-]{1,128}$")


class BawCommandBuilder:
    """Dựng lệnh baw. Chỉ tạo chuỗi lệnh, không chạy, không ký, không gửi."""

    @staticmethod
    def _signature(fn: dict) -> str:
        types = ",".join(i.get("type", "?") for i in fn.get("inputs", []))
        return f"{fn.get('name', '?')}({types})"

    @staticmethod
    def encode_calldata(abi: list, function: str, args: list) -> str:
        matches = [
            item
            for item in abi
            if isinstance(item, dict)
            and item.get("type") == "function"
            and item.get("name") == function
            and len(item.get("inputs", [])) == len(args)
        ]
        if not matches:
            raise ValueError(f"Không tìm thấy hàm '{function}' với {len(args)} tham số.")
        if len(matches) > 1:
            raise ValueError(f"Hàm '{function}' bị trùng tên, cần chọn rõ hơn.")

        fn = matches[0]
        types = [i.get("type", "") for i in fn.get("inputs", [])]
        if any(t.startswith("tuple") for t in types):
            raise ValueError("Chưa hỗ trợ tham số kiểu tuple.")

        values = []
        for t, v in zip(types, args):
            values.append(Web3.to_checksum_address(v) if t == "address" else v)

        selector = Web3.keccak(text=BawCommandBuilder._signature(fn))[:4]
        try:
            body = encode(types, values)
        except Exception:
            raise ValueError("Tham số không khớp kiểu dữ liệu của hàm.") from None
        return "0x" + (selector + body).hex()

    @staticmethod
    def preview_command(
        contract: str,
        sender: str,
        value_wei: int,
        calldata: str,
        chain_id: int = 56,
        gas_limit: int | None = None,
    ) -> list[str]:
        to_addr = BscReader.validate_address(contract)
        from_addr = BscReader.validate_address(sender)

        if not isinstance(value_wei, int) or value_wei < 0:
            raise ValueError("value_wei phải là số nguyên không âm.")
        if not isinstance(calldata, str) or not re.fullmatch(
            r"0x([0-9a-fA-F]{2})*", calldata
        ):
            raise ValueError("calldata phải là chuỗi hex bắt đầu bằng 0x.")
        if gas_limit is not None and (
            not isinstance(gas_limit, int) or not 21000 <= gas_limit <= 15000000
        ):
            raise ValueError("gas_limit phải nằm trong khoảng 21000 đến 15000000.")

        cmd = [
            "baw", "contract-call", "preview",
            "--binanceChainId", str(chain_id),
            "--from", from_addr,
            "--to", to_addr,
            "--value", str(value_wei),
            "--inputData", calldata,
        ]
        if gas_limit is not None:
            cmd += ["--gasLimit", str(gas_limit)]
        cmd.append("--json")
        return cmd

    @staticmethod
    def execute_command(request_id: str) -> list[str]:
        if not isinstance(request_id, str) or not REQUEST_ID_PATTERN.match(request_id):
            raise ValueError("requestId không hợp lệ.")
        return [
            "baw", "contract-call", "execute",
            "--requestId", request_id,
            "--json",
        ]

    @staticmethod
    def to_shell(cmd: list[str]) -> str:
        return shlex.join(cmd)
