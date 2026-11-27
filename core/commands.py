from core.security import AgentSecurity
from core.tools import ToolRegistry


class CommandRouter:
    """Chạy công cụ từ lệnh dạng: /tên_công_cụ tham_số1 tham_số2"""

    def __init__(self, tools: ToolRegistry):
        self._tools = tools

    @staticmethod
    def is_command(text) -> bool:
        return isinstance(text, str) and text.strip().startswith("/")

    def run(self, text: str):
        cleaned = AgentSecurity.validate_input(text)

        if not self.is_command(cleaned):
            raise ValueError("Lệnh phải bắt đầu bằng dấu '/'.")

        parts = cleaned[1:].split()
        if not parts:
            raise ValueError("Thiếu tên lệnh.")

        name, raw_args = parts[0], parts[1:]

        if name == "help":
            return self._tools.list_tools()

        args = [int(a) if a.isdigit() else a for a in raw_args]
        return self._tools.execute(name, *args)
