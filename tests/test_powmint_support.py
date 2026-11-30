import os
import unittest
from unittest.mock import MagicMock, patch

from web3 import Web3

from core.powmint import CachedExplorer, make_reader
from core.viewcall import ViewCaller

CONTRACT = "0xa74081fd9bc9623a2d9321223c35b41016a7fd65"
WALLET = "0xb85658e029a9a4c89511dda4c71c511af328a28f"


def fn(name, inputs=(), mutability="view"):
    return {
        "type": "function",
        "name": name,
        "stateMutability": mutability,
        "inputs": [{"name": "", "type": t} for t in inputs],
        "outputs": [],
    }


class TestBytes32ForViewCalls(unittest.TestCase):
    def test_hex_string_becomes_bytes(self):
        out = ViewCaller._convert("0x" + "ab" * 32, "bytes32")
        self.assertEqual(out, bytes.fromhex("ab" * 32))

    def test_bytes_pass_through(self):
        self.assertEqual(ViewCaller._convert(b"\x01" * 32, "bytes32"), b"\x01" * 32)

    def test_bad_values_rejected(self):
        for bad in ("0x12", "abc", 5, None, b"1" * 31, "0x" + "zz" * 32):
            with self.assertRaises(ValueError):
                ViewCaller._convert(bad, "bytes32")

    def test_work_of_call_end_to_end(self):
        abi = [fn("workOf", ["bytes32", "address", "uint256"])]
        explorer = MagicMock()
        explorer.get_abi.return_value = abi
        caller = ViewCaller(explorer, "http://127.0.0.1:9")
        w3 = MagicMock()
        getter = w3.eth.contract.return_value.get_function_by_signature
        getter.return_value.return_value.call.return_value = b"\x12" * 32
        caller._w3 = w3
        arg = "0x" + "ab" * 32
        result = caller.call(CONTRACT, "workOf", arg, WALLET, 0)
        getter.assert_called_once_with("workOf(bytes32,address,uint256)")
        getter.return_value.assert_called_once_with(
            bytes.fromhex("ab" * 32), Web3.to_checksum_address(WALLET), 0
        )
        self.assertEqual(result["ket_qua"], "0x" + "12" * 32)


class TestCachedExplorer(unittest.TestCase):
    def test_same_address_is_fetched_once(self):
        inner = MagicMock()
        inner.get_abi.return_value = [1]
        cached = CachedExplorer(inner)
        self.assertEqual(cached.get_abi("0xAbC"), [1])
        self.assertEqual(cached.get_abi("0xabc"), [1])
        inner.get_abi.assert_called_once_with("0xAbC")

    def test_different_addresses_are_fetched_separately(self):
        inner = MagicMock()
        inner.get_abi.side_effect = [[1], [2]]
        cached = CachedExplorer(inner)
        self.assertEqual(cached.get_abi("0x1"), [1])
        self.assertEqual(cached.get_abi("0x2"), [2])
        self.assertEqual(inner.get_abi.call_count, 2)


class TestMakeReader(unittest.TestCase):
    def test_reader_returns_only_the_result_value(self):
        with patch("core.viewcall.ViewCaller") as caller_class:
            caller_class.return_value.call.return_value = {"ham": "x()", "ket_qua": 7}
            read = make_reader(MagicMock())
            self.assertEqual(read("0xc", "bits", 1), 7)
            caller_class.return_value.call.assert_called_once_with("0xc", "bits", 1)


class TestSourceSafety(unittest.TestCase):
    def test_module_cannot_send_sign_or_run_commands(self):
        here = os.path.dirname(os.path.abspath(__file__))
        with open(os.path.join(here, "..", "core", "powmint.py"), encoding="utf-8") as f:
            source = f.read()
        for word in (
            "subprocess",
            "send_transaction",
            "send_raw_transaction",
            "sign_transaction",
            "run_execute",
            "grant(",
        ):
            self.assertNotIn(word, source)


if __name__ == "__main__":
    unittest.main()
