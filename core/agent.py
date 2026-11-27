from core.abi import AbiAnalyzer
from core.chain import BscReader
from core.commands import CommandRouter
from core.explorer import ExplorerClient
from core.llm import LocalAI
from core.logger import get_logger
from core.nft import NftReader
from core.permissions import Permissions
from core.security import AgentSecurity
from core.simulator import TxSimulator
from core.storage import MemoryStorage
from core.tools import ToolRegistry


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
        self._register_read_tools()
        self.commands = CommandRouter(self.tools)

    def abi_summary(self, address: str) -> dict:
        abi = self.explorer.get_abi(address)
        return AbiAnalyzer(abi).summary()

    def simulate_tx(
        self, contract: str, function: str, sender: str, value_wei: int, *args
    ) -> dict:
        abi = self.explorer.get_abi(contract)
        return self.simulator.simulate(
            contract, abi, function, list(args), sender, value_wei
        )

    def _register_read_tools(self) -> None:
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
            "simulate",
            self.simulate_tx,
            "Mô phỏng giao dịch, không ký, không gửi: "
            "/simulate <hợp_đồng> <hàm> <ví_công_khai> <giá_trị_wei> [tham_số...]",
            permission="read",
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
