from typing import Any, Callable

from core.permissions import Permissions


class ToolRegistry:
    def __init__(self, permissions: Permissions):
        self._permissions = permissions
        self._tools: dict[str, dict] = {}

    def register(
        self,
        name: str,
        func: Callable[..., Any],
        description: str = "",
        permission: str = "execute",
    ) -> None:
        if name in self._tools:
            raise ValueError(f"Công cụ đã tồn tại: {name}")
        self._tools[name] = {
            "func": func,
            "description": description,
            "permission": permission,
        }

    def list_tools(self) -> list[dict]:
        return [
            {
                "name": name,
                "description": tool["description"],
                "permission": tool["permission"],
            }
            for name, tool in self._tools.items()
        ]

    def execute(self, name: str, *args, **kwargs) -> Any:
        tool = self._tools.get(name)
        if tool is None:
            raise ValueError(f"Công cụ không tồn tại: {name}")

        if not self._permissions.is_allowed(tool["permission"]):
            raise PermissionError(
                f"Không có quyền '{tool['permission']}' để chạy công cụ: {name}"
            )

        return tool["func"](*args, **kwargs)
