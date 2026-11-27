from core.chain import BscReader
from core.llm import LocalAI
from core.logger import get_logger
from core.permissions import Permissions
from core.security import AgentSecurity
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
        self._register_read_tools()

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

    def ask(self, text: str) -> str:
        cleaned = AgentSecurity.validate_input(text)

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
