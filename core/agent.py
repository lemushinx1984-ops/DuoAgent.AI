from core.abi import AbiAnalyzer
from core.abifn import AbiInspector
from core.baw import BawCommandBuilder
from core.chain import BscReader
from core.commands import CommandRouter
from core.confirm import ConfirmationGate
from core.explorer import ExplorerClient
from core.llm import LocalAI
from core.logger import get_logger
from core.mint import MintFlow
from core.nft import NftReader
from core.permissions import Permissions
from core.runner import BawRunner
from core.security import AgentSecurity
from core.simulator import TxSimulator
from core.storage import MemoryStorage
from core.tools import ToolRegistry
from core.txinfo import TxReader


class DuoAgent:
    def __init__(self):
        self.logger = get_logger()
        self.local_ai = LocalAI()
        self.memory = MemoryStorage()
        self.permissions = Permissions()
        self.tools = ToolRegistry(self.permissions)
        self.chain = BscReader()
        self.nft = NftReader()
        self.explorer = ExplorerClient()
        self.simulator = TxSimulator()
        self.txreader = TxReader()
        self.gate = ConfirmationGate()
        self.runner = BawRunner()
        self.mint_flow = MintFlow(
            explorer=self.explorer,
            simulator=self.simulator,
            runner=self.runner,
            tx_reader=self.txreader,
            permissions=self.permissions,
        )
        self._register_tools()
        self.commands = CommandRouter(self.tools)

    def abi_summary(self, address: str) -> dict:
        abi = self.explorer.get_abi(address)
        return AbiAnalyzer(abi).summary()

    def abi_fn(self, contract: str, what: str = "write") -> dict:
        abi = self.explorer.get_abi(contract)
        return AbiInspector.describe(abi, what)

    def call_view(self, contract: str, function: str, *args) -> dict:
        from core.viewcall import ViewCaller

        return ViewCaller(self.explorer).call(contract, function, *args)

    def simulate_tx(
        self, contract: str, function: str, sender: str, value_wei: int, *args
    ) -> dict:
        abi = self.explorer.get_abi(contract)
        return self.simulator.simulate(
            contract, abi, function, list(args), sender, value_wei
        )

    def prepare_tx(
        self, contract: str, function: str, sender: str, value_wei: int, *args
    ) -> dict:
        plan = self.simulate_tx(contract, function, sender, value_wei, *args)
        if not plan.get("ok"):
            plan["ghi_chu"] = "Mô phỏng thất bại, không lập bản xác nhận."
            return plan
        return self.gate.prepare(contract, plan)

    def confirm_tx(self, code: str) -> dict:
        approved = self.gate.confirm(code)
        return {
            "trang_thai": "Đã xác nhận mã. CHƯA ký và CHƯA gửi giao dịch.",
            "ghi_chu": "Bước ký sẽ được nối qua Agentic Wallet ở giai đoạn sau.",
            "ham": approved["plan"]["ham"],
            "hop_dong": approved["contract"],
        }

    def baw_prepare_tx(
        self, contract: str, function: str, sender: str, value_wei: int, *args
    ) -> dict:
        abi = self.explorer.get_abi(contract)
        plan = self.simulator.simulate(
            contract, abi, function, list(args), sender, value_wei
        )
        if not plan.get("ok"):
            plan["ghi_chu"] = "Mô phỏng thất bại, không dựng lệnh baw."
            return plan

        data = BawCommandBuilder.encode_calldata(abi, function, list(args))
        cmd = BawCommandBuilder.preview_command(contract, sender, value_wei, data)
        return {
            "tom_tat": ConfirmationGate.summarize(contract, plan),
            "lenh_preview": BawCommandBuilder.to_shell(cmd),
            "luu_y": "Lệnh chỉ được in ra, chưa chạy. Chạy trên Termux rồi đọc kết quả.",
        }

    def mint_tx(
        self, contract: str, function: str, value_wei: int, *args
    ) -> dict:
        return self.mint_flow.run(contract, function, value_wei, *args)

    def _register_tools(self) -> None:
        self.tools.register(
            "bnb_balance",
            self.chain.get_bnb_balance,
            "Xem số dư BNB của một địa chỉ (chỉ đọc)",
            permission="read",
        )
        self.tools.register(
            "is_contract",
            self.chain.is_contract,
            "Kiểm tra địa chỉ có phải hợp đồng thông minh không (chỉ đọc)",
            permission="read",
        )
        self.tools.register(
            "nft_info",
            self.nft.get_info,
            "Đọc tên, ký hiệu, tổng cung của hợp đồng NFT ERC-721 (chỉ đọc)",
            permission="read",
        )
        self.tools.register(
            "nft_balance",
            self.nft.balance_of,
            "Xem một ví đang giữ bao nhiêu NFT của hợp đồng (chỉ đọc)",
            permission="read",
        )
        self.tools.register(
            "nft_owner",
            self.nft.owner_of,
            "Xem ai đang sở hữu một token ID của hợp đồng NFT (chỉ đọc)",
            permission="read",
        )
        self.tools.register(
            "abi_summary",
            self.abi_summary,
            "Tải ABI và tóm tắt các hàm của hợp đồng đã xác minh (chỉ đọc)",
            permission="read",
        )
        self.tools.register(
            "abi_fn",
            self.abi_fn,
            "Xem đầy đủ tham số hàm kể cả tuple (chỉ đọc): "
            "/abi_fn <hợp_đồng> [write|read|tên_hàm]",
            permission="read",
        )
        self.tools.register(
            "call",
            self.call_view,
            "Đọc dữ liệu hợp đồng bằng hàm view (chỉ đọc): "
            "/call <hợp_đồng> <hàm> [tham_số...]",
            permission="read",
        )
        self.tools.register(
            "tx_status",
            self.txreader.status,
            "Xem trạng thái một giao dịch từ txHash: chờ, thành công hay thất bại "
            "(chỉ đọc): /tx_status <txHash>",
            permission="read",
        )
        self.tools.register(
            "simulate",
            self.simulate_tx,
            "Mô phỏng giao dịch, không ký, không gửi: "
            "/simulate <hợp_đồng> <hàm> <ví_công_khai> <giá_trị_wei> [tham_số...]",
            permission="read",
        )
        self.tools.register(
            "prepare",
            self.prepare_tx,
            "Mô phỏng rồi lập bản tóm tắt kèm mã xác nhận, chưa ký: "
            "/prepare <hợp_đồng> <hàm> <ví_công_khai> <giá_trị_wei> [tham_số...]",
            permission="read",
        )
        self.tools.register(
            "baw_prepare",
            self.baw_prepare_tx,
            "Mô phỏng rồi in lệnh baw preview để chạy trên Termux, không tự chạy: "
            "/baw_prepare <hợp_đồng> <hàm> <ví_công_khai> <giá_trị_wei> [tham_số...]",
            permission="read",
        )
        self.tools.register(
            "mint",
            self.mint_tx,
            "Mint an toàn: mô phỏng, baw preview, kiểm tra, rồi hỏi YES. "
            "Quyền execute tắt thì dừng ở bước CHƯA GỬI: "
            "/mint <hợp_đồng> <hàm> <giá_trị_wei> [tham_số...]",
            permission="read",
        )
        self.tools.register(
            "confirm",
            self.confirm_tx,
            "Nhập mã xác nhận (cần quyền execute, hiện đang tắt): /confirm <mã>",
            permission="execute",
        )

    def ask(self, text: str) -> str:
        cleaned = AgentSecurity.validate_input(text)

        if CommandRouter.is_command(cleaned):
            return self._run_command(cleaned)

        history = self.memory.get_recent(10)
        lines = [f"{item['role']}: {item['content']}" for item in history]
        lines.append(f"user: {cleaned}")
        lines.append("assistant:")
        prompt = "\n".join(lines)

        self.logger.info("Đang gửi câu hỏi tới local AI")
        answer = self.local_ai.generate(prompt)

        self.memory.add("user", cleaned)
        self.memory.add("assistant", answer)

        return answer

    def _run_command(self, text: str) -> str:
        self.logger.info("Đang chạy lệnh")
        try:
            result = self.commands.run(text)
        except (ValueError, PermissionError, RuntimeError, TypeError) as exc:
            return f"Lỗi: {exc}"
        except Exception as exc:
            self.logger.error("Lệnh thất bại: %s", type(exc).__name__)
            return "Lệnh thất bại do lỗi không xác định."
        return self._format_result(result)

    @staticmethod
    def _format_result(result) -> str:
        if isinstance(result, list):
            lines = []
            for item in result:
                if isinstance(item, dict):
                    name = item.get("name", "?")
                    desc = item.get("description", "")
                    lines.append(f"/{name}: {desc}")
                else:
                    lines.append(str(item))
            return "\n".join(lines) if lines else "(trống)"
        if isinstance(result, dict):
            return "\n".join(f"{k}: {v}" for k, v in result.items())
        return str(result)
