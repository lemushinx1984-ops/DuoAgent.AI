READ_MUTABILITY = ("view", "pure")


def _type(item) -> str:
    kind = str(item.get("type", "?"))
    if kind.startswith("tuple"):
        inner = ",".join(_param(c) for c in item.get("components") or [])
        return f"({inner}){kind[5:]}"
    return kind


def _param(item) -> str:
    name = str(item.get("name", ""))
    return f"{_type(item)} {name}".strip()


class AbiInspector:
    """Mô tả chi tiết hàm trong ABI, kể cả tham số tuple. Chỉ đọc, không gọi mạng."""

    @staticmethod
    def _mutability(fn: dict) -> str:
        if "stateMutability" in fn:
            return fn["stateMutability"]
        if fn.get("constant"):
            return "view"
        return "payable" if fn.get("payable") else "nonpayable"

    @classmethod
    def _signature(cls, fn: dict) -> str:
        params = ", ".join(_param(i) for i in fn.get("inputs") or [])
        text = f"{fn.get('name', '?')}({params}) [{cls._mutability(fn)}]"
        outputs = fn.get("outputs") or []
        if outputs and cls._mutability(fn) in READ_MUTABILITY:
            text += " -> " + ", ".join(_param(o) for o in outputs)
        return text

    @classmethod
    def describe(cls, abi, what: str = "write") -> dict:
        if not isinstance(abi, list):
            raise ValueError("ABI phải là một danh sách.")
        functions = [
            f for f in abi if isinstance(f, dict) and f.get("type") == "function"
        ]

        if what == "read":
            picked = [f for f in functions if cls._mutability(f) in READ_MUTABILITY]
        elif what == "write":
            picked = [f for f in functions if cls._mutability(f) not in READ_MUTABILITY]
        else:
            picked = [f for f in functions if f.get("name") == what]

        if not picked:
            raise ValueError(f"Không có hàm '{what}' trong ABI.")

        picked.sort(key=lambda f: str(f.get("name", "")))
        return {str(i): cls._signature(f) for i, f in enumerate(picked, 1)}
