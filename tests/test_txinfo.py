import unittest
from unittest.mock import MagicMock

from web3 import Web3
from web3.exceptions import TransactionNotFound

from core.txinfo import TRANSFER_TOPIC, TxReader

TX = "0x" + "ab" * 32
NFT_CONTRACT = "0xbb4cdb9cbd36b01bd1cbaebf2de08d9173bc095c"
RECEIVER = "0x" + "11" * 20


def nft_log(token_id=302):
    return {
        "address": NFT_CONTRACT,
        "topics": [
            TRANSFER_TOPIC,
            b"\x00" * 32,
            b"\x00" * 12 + bytes.fromhex("11" * 20),
            token_id.to_bytes(32, "big"),
        ],
    }


def token_log():
    return {
        "address": NFT_CONTRACT,
        "topics": [
            TRANSFER_TOPIC,
            b"\x00" * 32,
            b"\x00" * 12 + bytes.fromhex("11" * 20),
        ],
    }


def make_receipt(status=1, logs=None):
    return {
        "status": status,
        "blockNumber": 1000,
        "from": RECEIVER,
        "to": NFT_CONTRACT,
        "gasUsed": 105715,
        "logs": logs if logs is not None else [],
    }


def make_reader(w3):
    reader = TxReader("http://127.0.0.1:9")
    reader._w3 = w3
    return reader


class TestValidateHash(unittest.TestCase):
    def test_valid_hash_is_lowercased(self):
        self.assertEqual(TxReader.validate_hash("0x" + "AB" * 32), TX)

    def test_rejects_bad_hashes(self):
        for bad in ("abc", "0x123", "0x" + "z" * 64, "ab" * 32, 123, None):
            with self.assertRaises(ValueError):
                TxReader.validate_hash(bad)


class TestStatus(unittest.TestCase):
    def test_not_found(self):
        w3 = MagicMock()
        w3.eth.get_transaction.side_effect = TransactionNotFound("x")
        result = make_reader(w3).status(TX)
        self.assertIn("Chưa thấy", result["trang_thai"])

    def test_pending(self):
        w3 = MagicMock()
        w3.eth.get_transaction_receipt.side_effect = TransactionNotFound("x")
        result = make_reader(w3).status(TX)
        self.assertIn("chờ", result["trang_thai"])

    def test_success_with_nft(self):
        w3 = MagicMock()
        w3.eth.get_transaction_receipt.return_value = make_receipt(
            1, [nft_log(302)]
        )
        w3.eth.block_number = 1010
        result = make_reader(w3).status(TX)
        self.assertEqual(result["trang_thai"], "THÀNH CÔNG")
        self.assertEqual(result["so_xac_nhan"], 11)
        self.assertEqual(result["gas_da_dung"], 105715)
        self.assertIn("token 302", result["nft_chuyen"])
        self.assertIn(Web3.to_checksum_address(RECEIVER), result["nft_chuyen"])

    def test_token_transfer_with_three_topics_is_ignored(self):
        w3 = MagicMock()
        w3.eth.get_transaction_receipt.return_value = make_receipt(1, [token_log()])
        w3.eth.block_number = 1010
        result = make_reader(w3).status(TX)
        self.assertNotIn("nft_chuyen", result)

    def test_failed_transaction(self):
        w3 = MagicMock()
        w3.eth.get_transaction_receipt.return_value = make_receipt(0, [nft_log()])
        w3.eth.block_number = 1010
        result = make_reader(w3).status(TX)
        self.assertIn("THẤT BẠI", result["trang_thai"])
        self.assertNotIn("nft_chuyen", result)

    def test_rpc_error_on_transaction(self):
        w3 = MagicMock()
        w3.eth.get_transaction.side_effect = ConnectionError("mat mang")
        with self.assertRaises(RuntimeError):
            make_reader(w3).status(TX)

    def test_rpc_error_on_receipt(self):
        w3 = MagicMock()
        w3.eth.get_transaction_receipt.side_effect = ConnectionError("mat mang")
        with self.assertRaises(RuntimeError):
            make_reader(w3).status(TX)

    def test_bad_hash_rejected_before_network(self):
        w3 = MagicMock()
        with self.assertRaises(ValueError):
            make_reader(w3).status("abc")
        w3.eth.get_transaction.assert_not_called()


if __name__ == "__main__":
    unittest.main()
