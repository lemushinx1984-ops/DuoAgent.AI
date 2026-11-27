import os
import unittest

from core.baw import BawCommandBuilder

SENDER = "0x" + "1" * 40


def fn(name, types, mutability="nonpayable"):
    return {
        "type": "function",
        "name": name,
        "stateMutability": mutability,
        "inputs": [{"name": f"p{i}", "type": t} for i, t in enumerate(types)],
        "outputs": [],
    }


ABI = [
    fn("mint", ["uint256"], "payable"),
    fn("transfer", ["address", "uint256"]),
    fn("dup", ["uint256"]),
    fn("dup", ["address"]),
    fn("gop", ["tuple"]),
]


class TestCalldata(unittest.TestCase):
    def test_mint_one_matches_known_selector(self):
        data = BawCommandBuilder.encode_calldata(ABI, "mint", [1])
        self.assertEqual(data, "0xa0712d68" + "0" * 63 + "1")

    def test_mint_twenty(self):
        data = BawCommandBuilder.encode_calldata(ABI, "mint", [20])
        self.assertEqual(data, "0xa0712d68" + "0" * 62 + "14")

    def test_transfer_encodes_address_and_amount(self):
        data = BawCommandBuilder.encode_calldata(ABI, "transfer", [SENDER, 1])
        self.assertEqual(
            data, "0xa9059cbb" + "0" * 24 + "1" * 40 + "0" * 63 + "1"
        )

    def test_unknown_function(self):
        with self.assertRaises(ValueError):
            BawCommandBuilder.encode_calldata(ABI, "khong_co", [])

    def test_wrong_arg_count(self):
        with self.assertRaises(ValueError):
            BawCommandBuilder.encode_calldata(ABI, "mint", [1, 2])

    def test_ambiguous_function(self):
        with self.assertRaises(ValueError):
            BawCommandBuilder.encode_calldata(ABI, "dup", [1])

    def test_tuple_not_supported(self):
        with self.assertRaises(ValueError):
            BawCommandBuilder.encode_calldata(ABI, "gop", [1])

    def test_wrong_type_value(self):
        with self.assertRaises(ValueError):
            BawCommandBuilder.encode_calldata(ABI, "mint", ["abc"])

    def test_negative_number(self):
        with self.assertRaises(ValueError):
            BawCommandBuilder.encode_calldata(ABI, "mint", [-1])

    def test_bad_address_argument(self):
        with self.assertRaises(ValueError):
            BawCommandBuilder.encode_calldata(ABI, "transfer", ["abc", 1])


class TestSourceSafety(unittest.TestCase):
    def test_module_never_runs_commands(self):
        here = os.path.dirname(os.path.abspath(__file__))
        path = os.path.join(here, "..", "core", "baw.py")
        with open(path, encoding="utf-8") as f:
            source = f.read()
        for word in ("subprocess", "os.system", "os.popen", "Popen"):
            self.assertNotIn(word, source)


if __name__ == "__main__":
    unittest.main()
