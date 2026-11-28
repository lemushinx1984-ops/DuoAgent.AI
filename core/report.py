from decimal import Decimal

from core.preview import PreviewChecker

CHAIN_LABEL = "BNB Smart Chain (56)"


def _dict(value) -> dict:
    return value if isinstance(value, dict) else {}


def _list(value) -> list:
    return value if isinstance(value, list) else []


def _bnb(wei) -> str:
    try:
        amount = Decimal(int(wei)) / Decimal(10**18)
    except (TypeError, ValueError, ArithmeticError):
        return "?"
    return format(amount.normalize(), "f")


def _mine(owner, wallet) -> bool:
    return isinstance(owner, str) and owner.lower() == str(wallet).lower()


def _count_line(label: str, items) -> str:
    n = len(_list(items))
    return f"- {label}: không có" if n == 0 else f"- {label}: CÓ ({n} mục)"


class ReportBuilder:
    """Soạn báo cáo xem trước và kết quả mint. Chỉ soạn chữ, không gọi mạng."""

    @staticmethod
    def _balance_text(changes, wallet) -> str:
        parts = []
        for raw in _list(changes):
            change = _dict(raw)
            amount = change.get("change")
            if isinstance(amount, bool) or not isinstance(amount, (int, float)):
                continue
            if amount == 0:
                continue
            desc = PreviewChecker._describe(change)
            if _mine(change.get("owner"), wallet) and amount > 0:
                parts.append(f"nhận {amount:g} {desc}")
            elif _mine(change.get("owner"), wallet):
                parts.append(f"MẤT {abs(amount):g} {desc}")
            else:
                parts.append(f"đi tới địa chỉ khác: {desc}")
        return "; ".join(parts) if parts else "không có"

    @staticmethod
    def preview(
        contract,
        wallet,
        value_wei,
        plan,
        preview,
        verdict,
        name=None,
        symbol=None,
        now_ms=None,
    ) -> str:
        body = _dict(_dict(preview).get("data"))
        sim = _dict(body.get("simulationResult"))
        risks = _dict(body.get("risks"))
        plan = _dict(plan)
        verdict = _dict(verdict)

        label = "mint miễn phí" if value_wei == 0 else "mint trả phí"
        lines = ["BẢN XEM TRƯỚC (chưa gửi gì)"]
        lines.append(f"- Chain: {CHAIN_LABEL}")
        lines.append(f"- Hợp đồng: {contract}")
        if name or symbol:
            lines.append(f"- Dự án: {name or '?'} ({symbol or '?'})")
        lines.append(f"- Hàm: {plan.get('ham', '?')}")
        lines.append(f"- Từ ví: {wallet}")
        lines.append(f"- Giá trị gửi: {_bnb(value_wei)} BNB ({label})")
        lines.append(f"- NFT dự kiến nhận: {verdict.get('nhan_duoc', 'không rõ')}")
        balance = ReportBuilder._balance_text(sim.get("balanceChanges"), wallet)
        lines.append(f"- balanceChanges: {balance}")
        lines.append(_count_line("allowanceChanges", sim.get("allowanceChanges")))
        lines.append(_count_line("authorityChanges", sim.get("authorityChanges")))

        risk_count = len(_list(risks.get("riskDetails"))) + len(
            _list(risks.get("riskBehaviors"))
        )
        if risk_count == 0:
            lines.append("- Cảnh báo rủi ro: không có")
        else:
            lines.append(f"- Cảnh báo rủi ro: CÓ ({risk_count} mục)")

        fee = plan.get("phi_gas_bnb", "không rõ")
        if value_wei == 0:
            lines.append(f"- Chi phí: chỉ gồm gas (khoảng {fee} BNB), không trả phí mint")
        else:
            lines.append(
                f"- Chi phí: phí mint {_bnb(value_wei)} BNB + gas (khoảng {fee} BNB)"
            )
        lines.append(f"- Gas dự kiến: {plan.get('gas_du_kien', 'không rõ')}")
        lines.append(f"- Kiểm tra preview: {verdict.get('ket_luan', 'không rõ')}")

        request_id = body.get("requestId")
        if isinstance(request_id, str):
            suffix = ""
            expires = body.get("expiresAt")
            if (
                now_ms is not None
                and isinstance(expires, (int, float))
                and not isinstance(expires, bool)
            ):
                left = max(0, int((expires - now_ms) / 1000))
                suffix = f" (hết hạn sau khoảng {left} giây)"
            lines.append(f"- Request ID: {request_id}{suffix}")

        return "\n".join(lines)

    @staticmethod
    def result(
        status,
        contract,
        wallet,
        value_wei,
        predicted_id=None,
        name=None,
        metadata=None,
    ) -> str:
        status = _dict(status)
        state = str(status.get("trang_thai", "không rõ"))

        if state == "THÀNH CÔNG":
            title = "ĐÃ MINT THÀNH CÔNG"
        elif "THẤT BẠI" in state:
            title = "MINT THẤT BẠI"
        else:
            title = "ĐÃ GỬI, CHƯA CÓ KẾT QUẢ CUỐI"

        mine = []
        for raw in _list(status.get("nft_list")):
            item = _dict(raw)
            same_contract = str(item.get("contract", "")).lower() == str(contract).lower()
            if _mine(item.get("to"), wallet) and same_contract:
                mine.append(item.get("token_id"))

        label = name or "NFT"
        lines = [title, f"- Trạng thái: {state}"]
        if mine:
            lines.append("- NFT nhận được: " + ", ".join(f"{label} #{t}" for t in mine))
        elif state == "THÀNH CÔNG":
            lines.append("- NFT nhận được: chưa thấy trong giao dịch")

        lines.append(f"- Hợp đồng: {contract}")
        lines.append(f"- Chain: {CHAIN_LABEL}")
        lines.append(f"- Ví nhận: {wallet}")
        lines.append(f"- Giá trị gửi: {_bnb(value_wei)} BNB")

        for key, text in (
            ("block", "Block"),
            ("so_xac_nhan", "Số xác nhận"),
            ("gas_da_dung", "Gas đã dùng"),
        ):
            if key in status:
                lines.append(f"- {text}: {status[key]}")
        if "phi_gas_bnb" in status:
            lines.append(f"- Phí gas: {status['phi_gas_bnb']} BNB")
        if metadata:
            lines.append(f"- Metadata: {metadata}")

        tx_hash = status.get("tx_hash")
        if isinstance(tx_hash, str):
            lines.append(f"- BscScan: https://bscscan.com/tx/{tx_hash}")

        if predicted_id is not None and mine and predicted_id not in mine:
            actual = ", ".join(f"#{t}" for t in mine)
            lines.append(
                f"- Ghi chú: preview dự kiến token #{predicted_id}, "
                f"nhưng token thực nhận on-chain là {actual} "
                "(có mint khác chen vào)."
            )

        return "\n".join(lines)
