import re
from decimal import Decimal

from web3 import Web3
from web3.exceptions import TransactionNotFound

from config.settings import settings

TX_HASH_PATTERN = re.compile(r"^0x[0-9a-fA-F]{64}$")
TRANSFER_TOPIC = bytes(Web3.keccak(text="Transfer(address,address,uint256)"))


class TxReader:
    """Đọc trạng thái giao dịch trên BSC. Chỉ đọc."""

    def __init__(self, rpc_url: str | None = None):
        url = rpc_url or settings.bsc_rpc_url
        self._w3 = Web3(
            Web3.HTTPProvider(url, request_kwargs={"timeout": settings.rpc_timeout})
        )

    @staticmethod
    def validate_hash(tx_hash) -> str:
        if not isinstance(tx_hash, str) or not TX_HASH_PATTERN.match(tx_hash):
            raise ValueError("txHash phải gồm 0x và 64 ký tự hex.")
        return tx_hash.lower()

    @staticmethod
    def _nft_events(receipt) -> list[dict]:
        events = []
        for log in receipt["logs"]:
            topics = log["topics"]
            if len(topics) == 4 and bytes(topics[0]) == TRANSFER_TOPIC:
                events.append(
                    {
                        "contract": log["address"],
                        "token_id": int.from_bytes(bytes(topics[3]), "big"),
                        "to": Web3.to_checksum_address(bytes(topics[2])[-20:]),
                    }
                )
        return events

    @staticmethod
    def _nft_transfers(receipt) -> list[str]:
        return [
            f"token {e['token_id']} -> {e['to']} (hợp đồng {e['contract']})"
            for e in TxReader._nft_events(receipt)
        ]

    @staticmethod
    def _fee_bnb(receipt) -> str | None:
        gas = receipt.get("gasUsed")
        price = receipt.get("effectiveGasPrice")
        if (
            not isinstance(gas, int)
            or not isinstance(price, int)
            or isinstance(gas, bool)
            or isinstance(price, bool)
        ):
            return None
        return format(Decimal(gas * price) / Decimal(10**18), "f")

    def status(self, tx_hash: str) -> dict:
        return self._lookup(tx_hash, False)

    def details(self, tx_hash: str) -> dict:
        return self._lookup(tx_hash, True)

    def _lookup(self, tx_hash: str, with_events: bool) -> dict:
        h = self.validate_hash(tx_hash)
        result = {"tx_hash": h}

        try:
            self._w3.eth.get_transaction(h)
        except TransactionNotFound:
            result["trang_thai"] = (
                "Chưa thấy giao dịch trên mạng (chưa lên block hoặc đã bị bỏ)."
            )
            return result
        except Exception:
            raise RuntimeError("Không gọi được BSC RPC.") from None

        try:
            receipt = self._w3.eth.get_transaction_receipt(h)
        except TransactionNotFound:
            result["trang_thai"] = "Đang chờ xác nhận (chưa vào block)."
            return result
        except Exception:
            raise RuntimeError("Không gọi được BSC RPC.") from None

        success = receipt["status"] == 1
        block = receipt["blockNumber"]
        result["trang_thai"] = "THÀNH CÔNG" if success else "THẤT BẠI (bị đảo ngược)"
        result["block"] = block

        try:
            result["so_xac_nhan"] = self._w3.eth.block_number - block + 1
        except Exception:
            result["so_xac_nhan"] = "không lấy được"

        result["tu_vi"] = receipt["from"]
        result["den"] = receipt["to"]
        result["gas_da_dung"] = receipt["gasUsed"]

        fee = self._fee_bnb(receipt)
        if fee is not None:
            result["phi_gas_bnb"] = fee

        if success:
            events = self._nft_events(receipt)
            if events:
                result["nft_chuyen"] = "; ".join(self._nft_transfers(receipt))
                if with_events:
                    result["nft_list"] = events

        return result
