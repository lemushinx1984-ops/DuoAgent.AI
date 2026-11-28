import os
import unittest
from unittest.mock import patch

from web3 import Web3

from core.automint import AutoMint

CONTRACT = "0x69b0b5756671680766d232eb4b0f39a34be5d852"
WALLET = "0xb85658e029A9a4c89511Dda4C71c511Af328A28F"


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
]


class FakeExplorer:
    def __init__(self, abi):
        self.abi = abi
        self.calls = []

    def get_abi(self, address):
        self.calls.append(address)
        return self.abi


class FakeSimulator:
    def __init__(self, ok_names=(), reasons=None, raise_for=()):
        self.ok_names = set(ok_names)
        self.reasons = reasons or {}
        self.raise_for = set(raise_for)
        self.calls = []

    def simulate(self, contract, abi, function, args, sender, value_wei):
        self.calls.append((function, list(args), value_wei))
        if function in self.raise_for:
            raise ValueError("loi du lieu")
        if function in self.ok_names:
            return {"ok": True, "gas_du_kien": 1}
        return {"ok": False, "giai_thich": self.reasons.get(function, "bi tu choi")}


class FakeFlow:
    def __init__(self):
        self.calls = []

    def run(self, contract, function, value_wei, *args):
        self.calls.append((contract, function, value_wei, args))
        return {"ket_qua": "CHƯA GỬI", "kiem_tra": "AN TOÀN"}


def make(abi, **sim_kwargs):
    explorer = FakeExplorer(abi)
    sim = FakeSimulator(**sim_kwargs)
    flow = FakeFlow()
    return AutoMint(explorer, sim, flow, wallet=WALLET), explorer, sim, flow


class TestArkyn(unittest.TestCase):
    def test_locked_today_stops_without_flow(self):
        reasons = {"mintFree": "free mint already used today", "mintPaid": "wrong price"}
        auto, _, sim, flow = make(ARKYN, reasons=reasons)
        out = auto.run(CONTRACT)
        self.assertEqual(out["ket_qua"], "DỪNG")
        self.assertIn("already used today", out["ung_vien"])
        self.assertIn("giá_wei", out["ly_do"])
        self.assertEqual(flow.calls, [])

    def test_open_hands_over_to_flow(self):
        auto, _, sim, flow = make(ARKYN, ok_names=["mintFree"])
        out = auto.run(CONTRACT)
        self.assertEqual(out["ket_qua"], "CHƯA GỬI")
        self.assertEqual(out["ham_da_chon"], "mintFree()")
        self.assertIn("mintFree(): mô phỏng OK", out["ung_vien"])
        checksum = Web3.to_checksum_address(CONTRACT)
        self.assertEqual(flow.calls, [(checksum, "mintFree", 0, ())])

    def test_every_simulation_uses_value_zero(self):
        auto, _, sim, flow = make(ARKYN, ok_names=["mintFree"])
        auto.run(CONTRACT)
        self.assertEqual(
            sorted(sim.calls), [("mintFree", [], 0), ("mintPaid", [], 0)]
        )


class TestChoosing(unittest.TestCase):
    def test_two_passing_functions_stop(self):
        auto, _, sim, flow = make(ARKYN, ok_names=["mintFree", "mintPaid"])
        out = auto.run(CONTRACT)
        self.assertEqual(out["ket_qua"], "DỪNG")
        self.assertIn("nhiều hàm", out["ly_do"])
        self.assertEqual(flow.calls, [])

    def test_function_filter_picks_one(self):
        auto, _, sim, flow = make(ARKYN, ok_names=["mintFree", "mintPaid"])
        out = auto.run(CONTRACT, "mintFree")
        self.assertEqual(out["ham_da_chon"], "mintFree()")
        self.assertEqual([c[0] for c in sim.calls], ["mintFree"])
        self.assertEqual(len(flow.calls), 1)

    def test_unknown_function_filter(self):
        auto, _, sim, flow = make(ARKYN, ok_names=["mintFree"])
        out = auto.run(CONTRACT, "khong_co")
        self.assertEqual(out["ket_qua"], "DỪNG")
        self.assertIn("Không thấy", out["ly_do"])
        self.assertEqual(flow.calls, [])

    def test_count_parameter_defaults_to_one(self):
        abi = [fn("mint", [("uint256", "count")])]
        auto, _, sim, flow = make(abi, ok_names=["mint"])
        out = auto.run(CONTRACT)
        self.assertEqual(sim.calls, [("mint", [1], 0)])
        self.assertEqual(flow.calls[0][3], (1,))
        self.assertEqual(out["ham_da_chon"], "mint(uint256)")

    def test_simulator_value_error_is_noted_not_fatal(self):
        auto, _, sim, flow = make(ARKYN, raise_for=["mintFree"])
        out = auto.run(CONTRACT)
        self.assertEqual(out["ket_qua"], "DỪNG")
        self.assertIn("loi du lieu", out["ung_vien"])


class TestNotAutomatic(unittest.TestCase):
    def test_proof_function_is_listed_not_run(self):
        abi = [fn("mint", [("uint256", "count"), ("bytes32[]", "proof")])]
        auto, _, sim, flow = make(abi, ok_names=["mint"])
        out = auto.run(CONTRACT)
        self.assertEqual(out["ket_qua"], "DỪNG")
        self.assertIn("chữ ký hoặc proof", out["ung_vien"])
        self.assertEqual(sim.calls, [])
        self.assertEqual(flow.calls, [])

    def test_needs_input_function_is_listed_not_run(self):
        abi = [fn("claim", [("uint256", "tokenId")])]
        auto, _, sim, flow = make(abi, ok_names=["claim"])
        out = auto.run(CONTRACT)
        self.assertEqual(out["ket_qua"], "DỪNG")
        self.assertIn("cần tham số riêng", out["ung_vien"])
        self.assertEqual(sim.calls, [])
        self.assertEqual(flow.calls, [])

    def test_no_candidates(self):
        abi = [fn("totalMinted", mutability="view"), fn("burn")]
        auto, _, sim, flow = make(abi)
        out = auto.run(CONTRACT)
        self.assertEqual(out["ket_qua"], "DỪNG")
        self.assertIn("Không thấy hàm mint", out["ly_do"])


class TestInputChecks(unittest.TestCase):
    def test_missing_wallet_raises(self):
        explorer = FakeExplorer(ARKYN)
        auto = AutoMint(explorer, FakeSimulator(), FakeFlow(), wallet=None)
        with patch("core.automint.settings.wallet_address", ""):
            with self.assertRaises(ValueError):
                auto.run(CONTRACT)
        self.assertEqual(explorer.calls, [])

    def test_wallet_from_settings(self):
        explorer = FakeExplorer(ARKYN)
        sim = FakeSimulator(ok_names=["mintFree"])
        auto = AutoMint(explorer, sim, FakeFlow(), wallet=None)
        with patch("core.automint.settings.wallet_address", WALLET):
            out = auto.run(CONTRACT)
        self.assertEqual(out["ket_qua"], "CHƯA GỬI")

    def test_bad_wallet_raises(self):
        explorer = FakeExplorer(ARKYN)
        auto = AutoMint(explorer, FakeSimulator(), FakeFlow(), wallet="abc")
        with self.assertRaises(ValueError):
            auto.run(CONTRACT)
        self.assertEqual(explorer.calls, [])

    def test_bad_contract_raises(self):
        auto, explorer, _, _ = make(ARKYN)
        with self.assertRaises(ValueError):
            auto.run("abc")
        self.assertEqual(explorer.calls, [])


class TestSourceSafety(unittest.TestCase):
    def test_module_cannot_send_or_sign(self):
        here = os.path.dirname(os.path.abspath(__file__))
        path = os.path.join(here, "..", "core", "automint.py")
        with open(path, encoding="utf-8") as f:
            source = f.read()
        for word in (
            "send_transaction",
            "send_raw_transaction",
            "sign_transaction",
            "subprocess",
            "run_execute",
            "grant(",
        ):
            self.assertNotIn(word, source)


if __name__ == "__main__":
    unittest.main()
