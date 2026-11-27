from web3 import Web3

from config.settings import settings
from core.chain import BscReader

ERC721_INTERFACE_ID = bytes.fromhex("80ac58cd")

ERC721_ABI = [
    {
        "name": "name",
        "type": "function",
        "stateMutability": "view",
        "inputs": [],
        "outputs": [{"name": "", "type": "string"}],
    },
    {
        "name": "symbol",
        "type": "function",
        "stateMutability": "view",
        "inputs": [],
        "outputs": [{"name": "", "type": "string"}],
    },
    {
        "name": "totalSupply",
        "type": "function",
        "stateMutability": "view",
        "inputs": [],
        "outputs": [{"name": "", "type": "uint256"}],
    },
    {
        "name": "balanceOf",
        "type": "function",
        "stateMutability": "view",
        "inputs": [{"name": "owner", "type": "address"}],
        "outputs": [{"name": "", "type": "uint256"}],
    },
    {
        "name": "ownerOf",
        "type": "function",
        "stateMutability": "view",
        "inputs": [{"name": "tokenId", "type": "uint256"}],
        "outputs": [{"name": "", "type": "address"}],
    },
    {
        "name": "supportsInterface",
        "type": "function",
        "stateMutability": "view",
        "inputs": [{"name": "interfaceId", "type": "bytes4"}],
        "outputs": [{"name": "", "type": "bool"}],
    },
]


class NftReader:
    """Chỉ đọc thông tin hợp đồng NFT ERC-721. Không ký, không gửi giao dịch."""

    def __init__(self, rpc_url: str | None = None):
        url = rpc_url or settings.bsc_rpc_url
        self._w3 = Web3(
            Web3.HTTPProvider(url, request_kwargs={"timeout": settings.rpc_timeout})
        )

    def _contract(self, address: str):
        checksum = BscReader.validate_address(address)
        return self._w3.eth.contract(address=checksum, abi=ERC721_ABI)

    @staticmethod
    def _safe(call):
        try:
            return call()
        except Exception:
            return None

    def get_info(self, address: str) -> dict:
        c = self._contract(address)
        supports = self._safe(
            lambda: c.functions.supportsInterface(ERC721_INTERFACE_ID).call()
        )
        return {
            "address": c.address,
            "name": self._safe(lambda: c.functions.name().call()),
            "symbol": self._safe(lambda: c.functions.symbol().call()),
            "total_supply": self._safe(lambda: c.functions.totalSupply().call()),
            "is_erc721": bool(supports),
        }

    def balance_of(self, address: str, owner: str) -> int:
        c = self._contract(address)
        owner_checksum = BscReader.validate_address(owner)
        return c.functions.balanceOf(owner_checksum).call()

    def owner_of(self, address: str, token_id: int) -> str:
        c = self._contract(address)
        if not isinstance(token_id, int) or token_id < 0:
            raise ValueError("token_id phải là số nguyên không âm.")
        return c.functions.ownerOf(token_id).call()
