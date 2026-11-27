import json

READ_MUTABILITY = ("view", "pure")


class AbiAnalyzer:
    """Phân tích ABI (danh sách hàm) của hợp đồng. Chỉ đọc dữ liệu, không gọi mạng."""

    def __init__(self, abi):
        if isinstance(abi, str):
            abi = json.loads(abi)
        if not isinstance(abi, list):
            raise ValueError("ABI phải là một danh sách.")
        self._functions = [
            item
            for item in abi
            if isinstance(item, dict) and item.get("type") == "function"
        ]

    @staticmethod
    def _signature(fn: dict) -> str:
        types = ",".join(i.get("type", "?") for i in fn.get("inputs", []))
        return f"{fn.get('name', '?')}({types})"

    @staticmethod
    def _mutability(fn: dict) -> str:
        if "stateMutability" in fn:
            return fn["stateMutability"]
        if fn.get("constant"):
            return "view"
        return "payable" if fn.get("payable") else "nonpayable"

    def read_functions(self) -> list[str]:
        return [
            self._signature(f)
            for f in self._functions
            if self._mutability(f) in READ_MUTABILITY
        ]

    def write_functions(self) -> list[str]:
        return [
            self._signature(f)
            for f in self._functions
            if self._mutability(f) not in READ_MUTABILITY
        ]

    def payable_functions(self) -> list[str]:
        return [
            self._signature(f)
            for f in self._functions
            if self._mutability(f) == "payable"
        ]

    def find(self, keyword: str) -> list[str]:
        key = keyword.lower()
        return [
            self._signature(f)
            for f in self._functions
            if key in f.get("name", "").lower()
        ]

    def summary(self) -> dict:
        return {
            "tong_ham": len(self._functions),
            "ham_doc": len(self.read_functions()),
            "ham_ghi": len(self.write_functions()),
            "ham_tra_tien": self.payable_functions(),
            "ham_mint": self.find("mint"),
            "ham_claim": self.find("claim"),
        }
