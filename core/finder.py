READ_MUTABILITY = ("view", "pure")
INCLUDE_WORDS = ("mint", "claim")
SKIP_PREFIXES = (
    "set", "toggle", "pause", "unpause", "withdraw", "reveal",
    "update", "add", "remove", "transfer", "approve",
)
SKIP_WORDS = ("owner", "admin", "team", "dev", "reserve", "airdrop", "treasury")
COUNT_WORDS = ("count", "quantity", "qty", "amount", "num")
PROOF_WORDS = ("proof", "signature", "sig", "merkle", "voucher", "nonce")
KIND_ORDER = {"free": 0, "payable": 1, "signature_or_proof": 2, "needs_input": 3}


class MintFinder:
    """Tìm và phân loại hàm mint/claim trong ABI. Chỉ phân tích, không gọi mạng."""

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

    @classmethod
    def _is_candidate(cls, fn) -> bool:
        if not isinstance(fn, dict) or fn.get("type") != "function":
            return False
        if cls._mutability(fn) in READ_MUTABILITY:
            return False
        name = str(fn.get("name", "")).lower()
        if not any(w in name for w in INCLUDE_WORDS):
            return False
        if name.startswith(SKIP_PREFIXES):
            return False
        if any(w in name for w in SKIP_WORDS):
            return False
        return True

    @classmethod
    def _describe(cls, fn: dict) -> dict:
        name = str(fn.get("name", ""))
        inputs = fn.get("inputs", [])
        payable = cls._mutability(fn) == "payable"
        types = [str(i.get("type", "")) for i in inputs]
        names = [str(i.get("name", "")).lower() for i in inputs]

        proofish = any(t.startswith("bytes") for t in types) or any(
            any(w in n for w in PROOF_WORDS) for n in names
        )

        if proofish:
            kind, auto = "signature_or_proof", None
        elif not inputs:
            kind, auto = ("payable" if payable else "free"), []
        elif (
            len(inputs) == 1
            and types[0] == "uint256"
            and "mint" in name.lower()
            and any(w in names[0] for w in COUNT_WORDS)
        ):
            kind, auto = ("payable" if payable else "free"), [1]
        else:
            kind, auto = "needs_input", None

        return {
            "ham": name,
            "chu_ky": cls._signature(fn),
            "kieu": kind,
            "payable": payable,
            "tham_so_mac_dinh": auto,
            "tham_so": [f"{t} {n}".strip() for t, n in zip(types, names)],
        }

    @classmethod
    def find_candidates(cls, abi) -> list[dict]:
        if not isinstance(abi, list):
            raise ValueError("ABI phải là một danh sách.")

        found = {}
        for fn in abi:
            if cls._is_candidate(fn):
                info = cls._describe(fn)
                found.setdefault(info["chu_ky"], info)

        return sorted(found.values(), key=lambda c: KIND_ORDER[c["kieu"]])
