import re

from config.settings import settings
from core.chain import BscReader
from core.pow import MAX_SUPPORTED_BITS, PowSolver, pow_hash

READ_MUTABILITY = ("view", "pure")


class PowMint:
    """Mint dạng PoW: đọc challenge, đào nonce, rồi giao cho MintFlow.

    Không tự ký, không tự gửi. Việc gửi do MintFlow quyết định sau khi bạn gõ YES.
    """

    def __init__(
        self,
        explorer,
        read,
        mint_flow,
        solver=None,
        wallet: str | None = None,
        max_seconds: int = 300,
        max_rounds: int = 3,
        progress=None,
    ):
        self._explorer = explorer
        self._read = read
        self._flow = mint_flow
        self._solver = solver or PowSolver()
        self._wallet = wallet
        self._max_seconds = max_seconds
        self._max_rounds = max_rounds
        self._progress = progress

    @staticmethod
    def detect(abi) -> dict | None:
        """Nhận ra hợp đồng PoW qua ABI. Trả về tên các hàm cần đọc, hoặc None."""
        if not isinstance(abi, list):
            return None

        found = {}
        for item in abi:
            if not isinstance(item, dict) or item.get("type") != "function":
                continue
            types = tuple(str(i.get("type", "")) for i in item.get("inputs") or [])
            if "stateMutability" in item:
                mutability = item["stateMutability"]
            else:
                mutability = "view" if item.get("constant") else "nonpayable"
            found[(item.get("name"), types)] = mutability

        def is_view(key) -> bool:
            return found.get(key) in READ_MUTABILITY

        if found.get(("mine", ("uint256",))) != "nonpayable":
            return None
        if not is_view(("workOf", ("bytes32", "address", "uint256"))):
            return None

        if is_view(("challenge", ())):
            challenge = "challenge"
        elif is_view(("minerView", ("address",))):
            challenge = "minerView"
        else:
            return None

        if is_view(("effectiveBits", ())):
            bits = "effectiveBits"
        elif is_view(("bits", ())):
            bits = "bits"
        else:
            return None

        used = "freeUsed" if is_view(("freeUsed", ("address",))) else None
        return {"challenge": challenge, "bits": bits, "used": used}

    @staticmethod
    def _stop(reason: str, **extra) -> dict:
        result = {"ket_qua": "DỪNG", "ly_do": reason}
        result.update(extra)
        return result

    @classmethod
    def _to_int(cls, value) -> int:
        if isinstance(value, bool):
            raise RuntimeError("Giá trị đọc được không phải số.")
        if isinstance(value, int) and value >= 0:
            return value
        if isinstance(value, (bytes, bytearray)):
            return int.from_bytes(bytes(value), "big")
        if isinstance(value, str):
            text = value.strip()
            if re.fullmatch(r"0x[0-9a-fA-F]+", text):
                return int(text, 16)
            if re.fullmatch(r"\d+", text):
                return int(text)
        if isinstance(value, (list, tuple)) and value:
            return cls._to_int(value[0])
        raise RuntimeError("Giá trị đọc được không phải số.")

    @staticmethod
    def _hex_of(value) -> str | None:
        if isinstance(value, (bytes, bytearray)):
            return bytes(value).hex()
        if isinstance(value, str):
            return value.strip().lower().removeprefix("0x")
        return None

    def _state(self, contract: str, wallet: str, names: dict) -> tuple[int, int]:
        args = [wallet] if names["challenge"] == "minerView" else []
        challenge = self._to_int(self._read(contract, names["challenge"], *args))
        bits = self._to_int(self._read(contract, names["bits"]))
        return challenge, bits

    def _formula_matches(self, contract: str, wallet: str, challenge: int) -> bool:
        try:
            expected = pow_hash(challenge, wallet, 0).hex()
        except ValueError:
            return False
        arg = "0x" + challenge.to_bytes(32, "big").hex()
        got = self._hex_of(self._read(contract, "workOf", arg, wallet, 0))
        return got == expected

    def run(self, contract: str, abi=None) -> dict:
        wallet_raw = self._wallet or settings.wallet_address
        if not wallet_raw:
            raise ValueError("Chưa cấu hình WALLET_ADDRESS.")
        wallet = BscReader.validate_address(wallet_raw)
        contract_addr = BscReader.validate_address(contract)

        if abi is None:
            abi = self._explorer.get_abi(contract_addr)
        names = self.detect(abi)
        if names is None:
            return self._stop(
                "Hợp đồng không phải mint PoW dạng đã hỗ trợ.", ket_qua="KHÔNG PHẢI POW"
            )

        if names["used"]:
            used = self._read(contract_addr, names["used"], wallet)
            if used is True or (used is not False and self._to_int(used) > 0):
                return self._stop("Ví này đã dùng lượt Free Mint, không đào.")

        challenge, bits = self._state(contract_addr, wallet, names)
        if not 1 <= bits <= MAX_SUPPORTED_BITS:
            return self._stop(
                f"Độ khó {bits} bit nằm ngoài khả năng đào "
                f"(tối đa {MAX_SUPPORTED_BITS} bit)."
            )

        if not self._formula_matches(contract_addr, wallet, challenge):
            return self._stop(
                "Công thức hash của hợp đồng khác công thức đã biết, không đào."
            )

        for _ in range(self._max_rounds):
            mined = self._solver.solve(
                challenge,
                wallet,
                bits,
                max_seconds=self._max_seconds,
                progress=self._progress,
            )
            if mined["ket_qua"] != "TÌM THẤY":
                return self._stop(
                    "Hết thời gian đào, chưa tìm thấy nonce.",
                    so_lan_thu=mined["so_lan_thu"],
                    giay=mined["giay"],
                )

            now_challenge, now_bits = self._state(contract_addr, wallet, names)
            if now_challenge == challenge and now_bits <= bits:
                break

            challenge, bits = now_challenge, now_bits
            if not 1 <= bits <= MAX_SUPPORTED_BITS:
                return self._stop(f"Độ khó đổi thành {bits} bit, ngoài khả năng đào.")
        else:
            return self._stop(
                f"Challenge hoặc độ khó đổi liên tục, đã dừng sau {self._max_rounds} lần đào."
            )

        nonce = mined["nonce"]
        out = dict(self._flow.run(contract_addr, "mine", 0, nonce))
        out["pow"] = (
            f"nonce {nonce}, {bits} bit, {mined['so_lan_thu']} lần thử, "
            f"{mined['giay']} giây"
        )
        return out


class CachedExplorer:
    """Nhớ ABI đã tải để không gọi explorer lặp lại trong một lần chạy."""

    def __init__(self, inner):
        self._inner = inner
        self._cache = {}

    def get_abi(self, address):
        key = str(address).lower()
        if key not in self._cache:
            self._cache[key] = self._inner.get_abi(address)
        return self._cache[key]


def make_reader(explorer):
    """Tạo hàm đọc dữ liệu hợp đồng (chỉ đọc) dùng cho PowMint."""
    from core.viewcall import ViewCaller

    caller = ViewCaller(CachedExplorer(explorer))

    def read(contract, function, *args):
        return caller.call(contract, function, *args)["ket_qua"]

    return read
