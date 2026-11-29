import time

from Crypto.Hash import keccak

from core.chain import BscReader

MAX_SUPPORTED_BITS = 40
PROGRESS_EVERY = 200_000
CLOCK_EVERY = 20_000


def _is_int(value) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def pow_hash(challenge: int, wallet: str, nonce: int) -> bytes:
    """keccak256(challenge[32 byte] || ví[20 byte] || nonce[32 byte])."""
    if not _is_int(challenge) or not 0 <= challenge < 2**256:
        raise ValueError("challenge phải là số nguyên từ 0 đến 2^256-1.")
    if not _is_int(nonce) or not 0 <= nonce < 2**256:
        raise ValueError("nonce phải là số nguyên từ 0 đến 2^256-1.")
    address = BscReader.validate_address(wallet)
    data = (
        challenge.to_bytes(32, "big")
        + bytes.fromhex(address[2:])
        + nonce.to_bytes(32, "big")
    )
    return keccak.new(digest_bits=256, data=data).digest()


def meets_difficulty(digest: bytes, bits: int) -> bool:
    """True nếu hash có ít nhất `bits` bit đầu bằng 0."""
    if not _is_int(bits) or not 1 <= bits <= 256:
        raise ValueError("bits phải từ 1 đến 256.")
    return int.from_bytes(digest, "big") < (1 << (256 - bits))


class PowSolver:
    """Tìm nonce cho PoW. Chỉ tính toán, không gọi mạng, không ký, không gửi."""

    def __init__(self, clock=time.monotonic):
        self._clock = clock

    def solve(
        self,
        challenge: int,
        wallet: str,
        bits: int,
        max_seconds: int = 300,
        start: int = 0,
        progress=None,
    ) -> dict:
        if not _is_int(challenge) or not 0 <= challenge < 2**256:
            raise ValueError("challenge phải là số nguyên từ 0 đến 2^256-1.")
        address = BscReader.validate_address(wallet)
        if not _is_int(bits) or not 1 <= bits <= MAX_SUPPORTED_BITS:
            raise ValueError(f"bits phải từ 1 đến {MAX_SUPPORTED_BITS}.")
        if not _is_int(max_seconds) or not 1 <= max_seconds <= 3600:
            raise ValueError("max_seconds phải từ 1 đến 3600.")
        if not _is_int(start) or not 0 <= start < 2**255:
            raise ValueError("start không hợp lệ.")

        prefix = challenge.to_bytes(32, "big") + bytes.fromhex(address[2:])
        target = 1 << (256 - bits)
        began = self._clock()
        n = start

        while True:
            data = prefix + n.to_bytes(32, "big")
            digest = keccak.new(digest_bits=256, data=data).digest()
            if int.from_bytes(digest, "big") < target:
                return {
                    "ket_qua": "TÌM THẤY",
                    "nonce": n,
                    "hash": digest.hex(),
                    "so_lan_thu": n - start + 1,
                    "giay": round(self._clock() - began, 1),
                }
            n += 1
            tried = n - start
            if progress and tried % PROGRESS_EVERY == 0:
                progress(tried)
            if tried % CLOCK_EVERY == 0 and self._clock() - began >= max_seconds:
                return {
                    "ket_qua": "HẾT THỜI GIAN",
                    "so_lan_thu": tried,
                    "giay": round(self._clock() - began, 1),
                    "ghi_chu": "Chưa tìm thấy nonce, hãy thử lại.",
                }
