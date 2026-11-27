from decimal import Decimal

from web3 import Web3

from config.settings import settings


class BscReader:
    """Chỉ đọc dữ liệu từ BSC. Không giữ khóa, không ký, không gửi giao dịch."""

    def __init__(self, rpc_url: str | None = None):
        url = rpc_url or settings.bsc_rpc_url
        self._w3 = Web3(
            Web3.HTTPProvider(url, request_kwargs={"timeout": settings.rpc_timeout})
        )

    @staticmethod
    def validate_address(address: str) -> str:
        if not isinstance(address, str) or not Web3.is_address(address):
            raise ValueError("Địa chỉ ví/hợp đồng không hợp lệ.")
        return Web3.to_checksum_address(address)

    def is_connected(self) -> bool:
        try:
            return bool(self._w3.is_connected())
        except Exception:
            return False

    def get_chain_id(self) -> int:
        return self._w3.eth.chain_id

    def get_block_number(self) -> int:
        return self._w3.eth.block_number

    def get_bnb_balance(self, address: str) -> Decimal:
        checksum = self.validate_address(address)
        wei = self._w3.eth.get_balance(checksum)
        return Decimal(str(Web3.from_wei(wei, "ether")))

    def is_contract(self, address: str) -> bool:
        checksum = self.validate_address(address)
        return len(self._w3.eth.get_code(checksum)) > 0
