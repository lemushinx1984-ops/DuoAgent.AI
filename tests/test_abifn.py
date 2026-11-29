import os
import unittest

from core.abifn import AbiInspector


def p(name, kind, components=None):
    item = {"name": name, "type": kind}
    if components is not None:
        item["components"] = components
    return item


def fn(name, inputs=(), mutability="nonpayable", outputs=()):
    return {
        "type": "function",
        "name": name,
        "stateMutability": mutability,
        "inputs": list(inputs),
        "outputs": list(outputs),
    }


REQUEST = p(
    "req",
    "tuple",
    [p("minter", "address"), p("nonce", "uint256"), p("deadline", "uint256")],
)
ABI = [
    fn("mintFree", [REQUEST, p("signature", "bytes")]),
    fn("mintPaid", [REQUEST, p("signature", "bytes")], "payable"),
    fn("setSigner", [p("signer", "address")]),
    fn("totalMinted", mutability="view", outputs=[p("", "uint256")]),
    fn("freeMintedPerWallet", [p("who", "address")], "view", [p("", "uint256")]),
    {"type": "event", "name": "Minted"},
    {"type": "constructor", "inputs": []},
]


class TestDescribe(unittest.TestCase):
    def test_tuple_components_are_expanded(self):
        out = AbiInspector.describe(ABI, "mintFree")
        self.assertEqual(
            out,
            {
                "1": "mintFree((address minter,uint256 nonce,uint256 deadline) req, "
                "bytes signature) [nonpayable]"
            },
        )

    def test_payable_is_marked(self):
        out = AbiInspector.describe(ABI, "mintPaid")
        self.assertTrue(out["1"].endswith("[payable]"))

    def test_write_lists_only_non_view_sorted(self):
        out = AbiInspector.describe(ABI, "write")
        names = [v.split("(")[0] for v in out.values()]
        self.assertEqual(names, ["mintFree", "mintPaid", "setSigner"])

    def test_default_is_write(self):
        self.assertEqual(
            AbiInspector.describe(ABI), AbiInspector.describe(ABI, "write")
        )

    def test_read_lists_views_with_outputs(self):
        out = AbiInspector.describe(ABI, "read")
        self.assertEqual(
            list(out.values()),
            [
                "freeMintedPerWallet(address who) [view] -> uint256",
                "totalMinted() [view] -> uint256",
            ],
        )

    def test_events_and_constructor_ignored(self):
        everything = list(AbiInspector.describe(ABI, "write").values()) + list(
            AbiInspector.describe(ABI, "read").values()
        )
        self.assertEqual(len(everything), 5)

    def test_overloads_are_all_listed(self):
        abi = [fn("mint"), fn("mint", [p("count", "uint256")])]
        out = AbiInspector.describe(abi, "mint")
        self.assertEqual(len(out), 2)

    def test_tuple_array_and_nested_tuple(self):
        inner = p("pair", "tuple", [p("a", "uint8"), p("b", "bool")])
        outer = p("items", "tuple[]", [p("id", "uint256"), inner])
        abi = [fn("batch", [outer])]
        text = AbiInspector.describe(abi, "batch")["1"]
        self.assertIn("((uint256 id,(uint8 a,bool b) pair)[] items)", text)

    def test_missing_components_do_not_crash(self):
        abi = [fn("weird", [p("x", "tuple")])]
        self.assertIn("weird(() x)", AbiInspector.describe(abi, "weird")["1"])


class TestErrors(unittest.TestCase):
    def test_unknown_function(self):
        with self.assertRaises(ValueError):
            AbiInspector.describe(ABI, "khong_co")

    def test_no_write_functions(self):
        with self.assertRaises(ValueError):
            AbiInspector.describe([fn("a", mutability="view")], "write")

    def test_non_list_abi(self):
        for bad in ({"type": "function"}, "abc", None):
            with self.assertRaises(ValueError):
                AbiInspector.describe(bad, "write")

    def test_old_style_abi(self):
        abi = [
            {"type": "function", "name": "a", "constant": True, "inputs": []},
            {"type": "function", "name": "b", "payable": True, "inputs": []},
        ]
        self.assertEqual(list(AbiInspector.describe(abi, "read").values()), ["a() [view]"])
        self.assertEqual(
            list(AbiInspector.describe(abi, "write").values()), ["b() [payable]"]
        )


class TestSourceSafety(unittest.TestCase):
    def test_module_has_no_imports(self):
        here = os.path.dirname(os.path.abspath(__file__))
        with open(os.path.join(here, "..", "core", "abifn.py"), encoding="utf-8") as f:
            self.assertNotIn("import ", f.read())


if __name__ == "__main__":
    unittest.main()
