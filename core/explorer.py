import json

import httpx

from config.settings import settings
from core.chain import BscReader


class ExplorerClient:
    """Tải ABI của hợp đồng đã xác minh từ explorer. Chỉ đọc."""

    def __init__(self, api_key: str | None = None, api_url: str | None = None):
        self._api_key = api_key if api_key is not None else settings.explorer_api_key
        self._api_url = api_url or settings.explorer_api_url

    def get_abi(self, address: str) -> list:
        checksum = BscReader.validate_address(address)

        if not self._api_key:
            raise RuntimeError(
                "Chưa có API key của explorer (biến EXPLORER_API_KEY)."
            )

        params = {
            "chainid": settings.bsc_chain_id,
            "module": "contract",
            "action": "getabi",
            "address": checksum,
            "apikey": self._api_key,
        }

        try:
            response = httpx.get(
                self._api_url, params=params, timeout=settings.rpc_timeout
            )
            response.raise_for_status()
            data = response.json()
        except (httpx.HTTPError, ValueError):
            # Không in lại lỗi gốc vì nó có thể chứa đường dẫn kèm API key
            raise RuntimeError("Không gọi được explorer API.") from None

        if str(data.get("status")) != "1":
            reason = str(data.get("result") or data.get("message") or "không rõ")
            reason = reason.replace(self._api_key, "***")
            raise RuntimeError(f"Explorer không trả về ABI: {reason}")

        try:
            abi = json.loads(data["result"])
        except (ValueError, TypeError, KeyError):
            raise RuntimeError("ABI từ explorer không hợp lệ.") from None

        if not isinstance(abi, list):
            raise RuntimeError("ABI từ explorer không hợp lệ.")

        return abi
