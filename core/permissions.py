class Permissions:
    def __init__(self):
        self._permissions = {
            "read": True,
            "analyze": True,
            "execute": False,
            "transfer": False,
        }

    def is_allowed(self, name: str) -> bool:
        return self._permissions.get(name, False)

    def grant(self, name: str) -> None:
        if name not in self._permissions:
            raise ValueError(f"Quyền không tồn tại: {name}")
        self._permissions[name] = True

    def revoke(self, name: str) -> None:
        if name not in self._permissions:
            raise ValueError(f"Quyền không tồn tại: {name}")
        self._permissions[name] = False
