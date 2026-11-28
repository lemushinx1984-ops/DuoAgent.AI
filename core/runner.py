import re
import subprocess

from core.baw import BawCommandBuilder
from core.preview import PreviewChecker

PREVIEW_PREFIX = ["baw", "contract-call", "preview"]
ALLOWED_PREVIEW_FLAGS = {
    "--binanceChainId",
    "--from",
    "--to",
    "--value",
    "--inputData",
    "--gasLimit",
}
REQUEST_ID_PATTERN = re.compile(r"^[A-Za-z0-9_-]{1,128}$")


class BawRunner:
    """Chạy baw preview và baw execute, và chỉ hai lệnh đó.

    execute chỉ chạy với requestId do chính bộ chạy này nhận từ preview.
    """

    def __init__(self, run=subprocess.run, timeout: int = 90):
        self._run = run
        self._timeout = timeout
        self._known_ids: set[str] = set()

    @staticmethod
    def _validate_preview(cmd) -> None:
        if not isinstance(cmd, list) or not all(isinstance(t, str) for t in cmd):
            raise ValueError("Lệnh preview phải là danh sách chuỗi.")
        if cmd[:3] != PREVIEW_PREFIX:
            raise ValueError("Chỉ được chạy 'baw contract-call preview'.")

        i = 3
        has_json = False
        while i < len(cmd):
            flag = cmd[i]
            if flag == "--json":
                has_json = True
                i += 1
            elif flag in ALLOWED_PREVIEW_FLAGS:
                if i + 1 >= len(cmd):
                    raise ValueError(f"Tùy chọn {flag} thiếu giá trị.")
                i += 2
            else:
                raise ValueError(f"Tùy chọn không được phép: {flag}")
        if not has_json:
            raise ValueError("Lệnh preview phải có --json.")

    def _exec(self, cmd: list[str]) -> dict:
        try:
            done = self._run(
                cmd,
                capture_output=True,
                text=True,
                timeout=self._timeout,
                shell=False,
                check=False,
            )
        except FileNotFoundError:
            raise RuntimeError("Không tìm thấy lệnh baw trên máy này.") from None
        except subprocess.TimeoutExpired:
            raise RuntimeError("Lệnh baw chạy quá lâu, đã dừng.") from None

        output = (done.stdout or "").strip()
        if not output:
            raise RuntimeError("baw không trả về kết quả.")
        return PreviewChecker.parse(output)

    def run_preview(self, cmd: list[str]) -> dict:
        self._validate_preview(cmd)
        result = self._exec(cmd)

        body = result.get("data") if isinstance(result, dict) else None
        if result.get("success") is True and isinstance(body, dict):
            request_id = body.get("requestId")
            if isinstance(request_id, str) and REQUEST_ID_PATTERN.match(request_id):
                self._known_ids.add(request_id)
        return result

    def run_execute(self, request_id: str) -> dict:
        cmd = BawCommandBuilder.execute_command(request_id)
        if request_id not in self._known_ids:
            raise PermissionError(
                "requestId này không đến từ một lần preview của bộ chạy."
            )
        self._known_ids.discard(request_id)
        return self._exec(cmd)
