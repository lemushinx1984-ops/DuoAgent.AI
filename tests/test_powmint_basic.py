import unittest

from core.powmint import PowMint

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


def hiscore_abi(skip=()):
    items = [
        fn("mine", ["uint256"], "nonpayable"),
        fn("workOf", ["bytes32", "address", "uint256"]),
        fn("challenge"),
        fn("minerView", ["address"]),
        fn("effectiveBits"),
        fn("bits"),
        fn("freeUsed", ["address"]),
        fn("buy", ["uint256"], "payable"),
    ]
    return [i for i in items if i["name"] not in skip]


class TestDetect(unittest.TestCase):
    def test_hiscore_like_contract(self):
        self.assertEqual(
            PowMint.detect(hiscore_abi()),
            {"challenge": "challenge", "bits": "effectiveBits", "used": "freeUsed"},
        )

    def test_miner_view_is_used_when_challenge_missing(self):
        names = PowMint.detect(hiscore_abi(skip=["challenge"]))
        self.assertEqual(names["challenge"], "minerView")

    def test_bits_is_used_when_effective_bits_missing(self):
        names = PowMint.detect(hiscore_abi(skip=["effectiveBits"]))
        self.assertEqual(names["bits"], "bits")

    def test_free_used_is_optional(self):
        names = PowMint.detect(hiscore_abi(skip=["freeUsed"]))
        self.assertIsNone(names["used"])

    def test_missing_required_functions(self):
        for skip in (["mine"], ["workOf"], ["challenge", "minerView"], ["effectiveBits", "bits"]):
            self.assertIsNone(PowMint.detect(hiscore_abi(skip=skip)), skip)

    def test_payable_mine_is_not_supported(self):
        abi = hiscore_abi(skip=["mine"]) + [fn("mine", ["uint256"], "payable")]
        self.assertIsNone(PowMint.detect(abi))

    def test_view_mine_is_not_supported(self):
        abi = hiscore_abi(skip=["mine"]) + [fn("mine", ["uint256"], "view")]
        self.assertIsNone(PowMint.detect(abi))

    def test_wrong_work_of_types(self):
        abi = hiscore_abi(skip=["workOf"]) + [fn("workOf", ["uint256", "address", "uint256"])]
        self.assertIsNone(PowMint.detect(abi))

    def test_old_style_abi_without_state_mutability(self):
        abi = [
            {"type": "function", "name": "mine", "inputs": [{"type": "uint256"}]},
            {
                "type": "function",
                "name": "workOf",
                "constant": True,
                "inputs": [{"type": "bytes32"}, {"type": "address"}, {"type": "uint256"}],
            },
            {"type": "function", "name": "challenge", "constant": True, "inputs": []},
            {"type": "function", "name": "bits", "constant": True, "inputs": []},
        ]
        self.assertEqual(
            PowMint.detect(abi), {"challenge": "challenge", "bits": "bits", "used": None}
        )

    def test_junk_input(self):
        for bad in (None, "abc", {"type": "function"}, 5):
            self.assertIsNone(PowMint.detect(bad))
        self.assertIsNone(PowMint.detect(["x", 5, None, {"type": "event"}]))


class TestToInt(unittest.TestCase):
    def test_accepted_values(self):
        self.assertEqual(PowMint._to_int(5), 5)
        self.assertEqual(PowMint._to_int(0), 0)
        self.assertEqual(PowMint._to_int("0x10"), 16)
        self.assertEqual(PowMint._to_int("123"), 123)
        self.assertEqual(PowMint._to_int(b"\x01\x00"), 256)
        self.assertEqual(PowMint._to_int([7, 9]), 7)
        self.assertEqual(PowMint._to_int((" 0x0a ",)), 10)

    def test_rejected_values(self):
        for bad in (True, False, None, -1, "abc", "", [], 1.5):
            with self.assertRaises(RuntimeError, msg=str(bad)):
                PowMint._to_int(bad)


class TestHexOf(unittest.TestCase):
    def test_values(self):
        self.assertEqual(PowMint._hex_of(b"\xab\xcd"), "abcd")
        self.assertEqual(PowMint._hex_of("0xABCD"), "abcd")
        self.assertEqual(PowMint._hex_of(" abcd "), "abcd")
        self.assertIsNone(PowMint._hex_of(None))
        self.assertIsNone(PowMint._hex_of(5))


if __name__ == "__main__":
    unittest.main()
