import json
import re

ADDRESS_PATTERN = re.compile(r"^0x[0-9a-fA-F]{40}$")


class PreviewChecker:
    """Đọc kết quả `baw contract-call preview --json` và kiểm tra an toàn.

    Chỉ đọc dữ liệu có sẵn. Không chạy lệnh, không ký, không gửi giao dịch.
    """

    @staticmethod
    def parse(raw) -> dict:
        data = raw
        if isinstance(raw, str):
            try:
                data = json.loads(raw)
            except ValueError:
                raise ValueError("Kết quả preview không phải JSON hợp lệ.") from None
        if not isinstance(data, dict):
            raise ValueError("Kết quả preview không hợp lệ.")
        return data

    @staticmethod
    def _address(value, name: str) -> str:
        if not isinstance(value, str) or not ADDRESS_PATTERN.match(value):
            raise ValueError(f"{name} không hợp lệ.")
        return value.lower()

    @staticmethod
    def _same(a, b) -> bool:
        return isinstance(a, str) and isinstance(b, str) and a.lower() == b.lower()

    @staticmethod
    def _dict(value) -> dict:
        return value if isinstance(value, dict) else {}

    @staticmethod
    def _describe(change: dict) -> str:
        kind = change.get("tokenType", "?")
        token_id = change.get("tokenId")
        if isinstance(token_id, str) and token_id.startswith("0x"):
            try:
                return f"{kind} #{int(token_id, 16)}"
            except ValueError:
                pass
        if token_id is not None:
            return f"{kind} #{token_id}"
        return str(kind)

    @staticmethod
    def _result(reasons: list, received: list) -> dict:
        safe = not reasons
        return {
            "ket_luan": "AN TOÀN" if safe else "KHÔNG AN TOÀN",
            "nhan_duoc": "; ".join(received) if received else "không có",
            "ly_do": (
                "Không thấy dấu hiệu bất thường trong bản xem trước."
                if safe
                else "; ".join(reasons)
            ),
            "luu_y": "Preview chỉ là mô phỏng, quyết định cuối thuộc về bạn.",
        }

    def check(
        self,
        raw,
        owner: str,
        contract: str,
        selector: str | None = None,
        expect_receive: bool = True,
    ) -> dict:
        data = self.parse(raw)
        owner_addr = self._address(owner, "Địa chỉ ví")
        contract_addr = self._address(contract, "Địa chỉ hợp đồng")

        if data.get("success") is not True:
            error = self._dict(data.get("error"))
            message = error.get("message") or "không rõ"
            return self._result([f"Preview không thành công: {message}"], [])

        body = self._dict(data.get("data"))
        if not body:
            return self._result(["Thiếu phần data trong kết quả preview."], [])

        parsed = self._dict(body.get("parsedTx"))
        sim = self._dict(body.get("simulationResult"))
        risks = self._dict(body.get("risks"))
        reasons = []
        received = []

        if not self._same(parsed.get("contractAddress"), contract_addr):
            reasons.append("Hợp đồng trong preview không khớp hợp đồng dự định.")

        if selector is not None and not self._same(parsed.get("action"), selector):
            reasons.append("Hàm trong preview không khớp hàm dự định.")

        if sim.get("simulationErrorDetail"):
            reasons.append("Mô phỏng báo lỗi.")
        if sim.get("authorityChanges"):
            reasons.append("Có thay đổi quyền (authorityChanges).")
        if sim.get("allowanceChanges"):
            reasons.append("Có thay đổi hạn mức hoặc approve (allowanceChanges).")
        if risks.get("riskDetails"):
            reasons.append("Có cảnh báo rủi ro (riskDetails).")
        if risks.get("riskBehaviors"):
            reasons.append("Có hành vi rủi ro (riskBehaviors).")

        for change in sim.get("balanceChanges") or []:
            if not isinstance(change, dict):
                continue
            amount = change.get("change")
            if isinstance(amount, bool) or not isinstance(amount, (int, float)):
                continue
            mine = self._same(change.get("owner"), owner_addr)
            desc = self._describe(change)
            if amount < 0 and mine:
                reasons.append(f"Ví của bạn bị mất: {desc}")
            elif amount > 0 and mine:
                received.append(desc)
            elif amount > 0:
                reasons.append(f"Tài sản đi tới địa chỉ khác ví của bạn: {desc}")

        if expect_receive and not received:
            reasons.append("Không thấy bạn nhận được NFT hoặc token nào.")

        return self._result(reasons, received)
