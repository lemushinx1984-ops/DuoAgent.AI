import sqlite3
from pathlib import Path

from config.settings import settings


class MemoryStorage:
    def __init__(self, db_path: str | None = None):
        self._db_path = db_path or settings.memory_db_path
        if self._db_path != ":memory:":
            Path(self._db_path).parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(self._db_path)
        self._create_table()

    def _create_table(self) -> None:
        with self._conn:
            self._conn.execute(
                """
                CREATE TABLE IF NOT EXISTS memories (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    role TEXT NOT NULL,
                    content TEXT NOT NULL,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
                """
            )

    def add(self, role: str, content: str) -> None:
        with self._conn:
            self._conn.execute(
                "INSERT INTO memories (role, content) VALUES (?, ?)",
                (role, content),
            )

    def get_recent(self, limit: int = 10) -> list[dict]:
        if limit <= 0:
            return []
        rows = self._conn.execute(
            "SELECT role, content FROM memories ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
        return [{"role": r, "content": c} for r, c in reversed(rows)]

    def clear(self) -> None:
        with self._conn:
            self._conn.execute("DELETE FROM memories")

    def close(self) -> None:
        self._conn.close()
