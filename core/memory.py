class AgentMemory:
    def __init__(self, max_items: int = 100):
        self._items: list[dict] = []
        self._max_items = max_items

    def add(self, role: str, content: str) -> None:
        self._items.append({"role": role, "content": content})
        if len(self._items) > self._max_items:
            self._items = self._items[-self._max_items:]

    def get_recent(self, limit: int = 10) -> list[dict]:
        if limit <= 0:
            return []
        return self._items[-limit:]

    def clear(self) -> None:
        self._items.clear()
