import os
import unittest

from core.finder import MintFinder


def fn(name, inputs=(), mutability="nonpayable"):
    return {
        "type": "function",
        "name": name,
        "stateMutability": mutability,
        "inputs": [{"name": n, "type": t} for t, n in inputs],
        "outputs": [],
    }


ARKYN = [
    fn("mintFree"),
    fn("mintPaid", mutability="payable"),
    fn("setMintActive", [("bool", "active")]),
    fn("mintActive", mutability="view"),
    fn("totalMinted", mutability="view"),
    fn("mintedBy", [("address", "who")], "view"),
    fn("transferFrom", [("address", "a"), ("address", "b"), ("uint256", "id")]),
]

PIXELS = [
    fn("mint", [("uint256", "count")], "payable"),
    fn("claimFree", [("uint256", "nonce")]),
    fn("price", mutability="view"),
]


def by_name(items):
    return {c["ham"]: c for c in items}


class TestRealContracts(unittest.TestCase):
    def test_arkyn(self):
        found = MintFinder.find_candidates(ARKYN)
        self.assertEqual([c["ham"] for c in found], ["mintFree", "mintPaid"])
        self.assertEqual(found[0]["kieu"], "free")
        self.assertEqual(found[0]["tham_so_mac_dinh"], [])
        self.assertEqual(found[1]["kieu"], "payable")
        self.assertTrue(found[1]["payable"])

    def test_pixels(self):
        found = by_name(MintFinder.find_candidates(PIXELS))
        self.assertEqual(found["mint"]["kieu"], "payable")
        self.assertEqual(found["mint"]["tham_so_mac_dinh"], [1])
        self.assertEqual(found["mint"]["chu_ky"], "mint(uint256)")
        self.assertEqual(found["claimFree"]["kieu"], "signature_or_proof")
        self.assertIsNone(found["claimFree"]["tham_so_mac_dinh"])


class TestClassification(unittest.TestCase):
    def kind(self, abi_item):
        return MintFinder.find_candidates([abi_item])[0]["kieu"]

    def test_proof_array_is_signature_or_proof(self):
        item = fn("mint", [("uint256", "count"), ("bytes32[]", "proof")], "payable")
        self.assertEqual(self.kind(item), "signature_or_proof")

    def test_signature_bytes_is_signature_or_proof(self):
        item = fn("mintWithSig", [("uint256", "amount"), ("bytes", "signature")])
        self.assertEqual(self.kind(item), "signature_or_proof")

    def test_claim_with_token_id_needs_input(self):
        self.assertEqual(self.kind(fn("claim", [("uint256", "tokenId")])), "needs_input")

    def test_claim_without_inputs_is_free(self):
        self.assertEqual(self.kind(fn("claim")), "free")

    def test_unnamed_parameter_needs_input(self):
        self.assertEqual(self.kind(fn("mint", [("uint256", "")])), "needs_input")

    def test_mint_to_address_needs_input(self):
        item = fn("mintTo", [("address", "to"), ("uint256", "count")])
        self.assertEqual(self.kind(item), "needs_input")

    def test_quantity_name_is_count(self):
        item = fn("mint", [("uint256", "_quantity")])
        found = MintFinder.find_candidates([item])[0]
        self.assertEqual(found["tham_so_mac_dinh"], [1])


class TestFiltering(unittest.TestCase):
    def names(self, abi):
        return [c["ham"] for c in MintFinder.find_candidates(abi)]

    def test_owner_and_admin_functions_skipped(self):
        abi = [
            fn("ownerMint", [("address", "to"), ("uint256", "n")]),
            fn("adminMint"),
            fn("devMint"),
            fn("airdropMint"),
            fn("reserveMint"),
        ]
        self.assertEqual(self.names(abi), [])

    def test_setters_skipped(self):
        abi = [fn("setMintPrice", [("uint256", "p")]), fn("toggleMint")]
        self.assertEqual(self.names(abi), [])

    def test_view_functions_skipped(self):
        self.assertEqual(self.names([fn("totalMinted", mutability="view")]), [])

    def test_non_function_items_ignored(self):
        abi = [{"type": "event", "name": "Minted"}, {"type": "constructor"}, "x", 5]
        self.assertEqual(self.names(abi), [])

    def test_unrelated_functions_skipped(self):
        self.assertEqual(self.names([fn("burn"), fn("approve")]), [])

    def test_empty_abi(self):
        self.assertEqual(MintFinder.find_candidates([]), [])


class TestOrderingAndDuplicates(unittest.TestCase):
    def test_free_before_payable(self):
        abi = [fn("mintPaid", mutability="payable"), fn("mintFree")]
        names = [c["ham"] for c in MintFinder.find_candidates(abi)]
        self.assertEqual(names, ["mintFree", "mintPaid"])

    def test_duplicate_signatures_listed_once(self):
        abi = [fn("mintFree"), fn("mintFree")]
        self.assertEqual(len(MintFinder.find_candidates(abi)), 1)

    def test_overloads_are_listed_separately(self):
        abi = [fn("mint"), fn("mint", [("uint256", "count")])]
        sigs = [c["chu_ky"] for c in MintFinder.find_candidates(abi)]
        self.assertEqual(sorted(sigs), ["mint()", "mint(uint256)"])

    def test_non_list_raises(self):
        for bad in ({"type": "function"}, "abc", None):
            with self.assertRaises(ValueError):
                MintFinder.find_candidates(bad)


class TestSourceSafety(unittest.TestCase):
    def test_finder_has_no_imports(self):
        here = os.path.dirname(os.path.abspath(__file__))
        path = os.path.join(here, "..", "core", "finder.py")
        with open(path, encoding="utf-8") as f:
            source = f.read()
        self.assertNotIn("import ", source)


if __name__ == "__main__":
    unittest.main()
