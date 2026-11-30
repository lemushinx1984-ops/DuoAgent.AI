import unittest

from core.pow import MAX_SUPPORTED_BITS, meets_difficulty, pow_hash
from core.powmint import PowMint
from powmint_fakes import (
    ABI,
    ABI_MINER_VIEW,
    CH1,
    CONTRACT,
    CONTRACT_CS,
    WALLET,
    WALLET_CS,
    FakeExplorer,
    FakeFlow,
    FakeRead,
    FakeSolver,
    fn,
    found,
    make,
    work_of,
)


class TestSuccess(unittest.TestCase):
    def test_real_solver_end_to_end(self):
        miner, explorer, read, flow = make()
        out = miner.run(CONTRACT)
        contract, function, value, args = flow.calls[0]
        nonce = args[0]
        self.assertEqual((contract, function, value), (CONTRACT_CS, "mine", 0))
        self.assertTrue(meets_difficulty(pow_hash(CH1, WALLET, nonce), 8))
        self.assertEqual(out["ket_qua"], "CHƯA GỬI")
        self.assertEqual(out["kiem_tra"], "AN TOÀN")
        self.assertIn(f"nonce {nonce}, 8 bit", out["pow"])

    def test_formula_is_checked_with_work_of_before_mining(self):
        miner, explorer, read, flow = make(solver=FakeSolver([found(5)]))
        miner.run(CONTRACT)
        work_calls = [c for c in read.calls if c[0] == "workOf"]
        arg = "0x" + CH1.to_bytes(32, "big").hex()
        self.assertEqual(work_calls, [("workOf", (arg, WALLET_CS, 0))])

    def test_miner_view_receives_wallet(self):
        miner, explorer, read, flow = make(
            abi=ABI_MINER_VIEW, solver=FakeSolver([found(5)]), minerView=[CH1], bits=[8]
        )
        miner.run(CONTRACT)
        self.assertIn(("minerView", (WALLET_CS,)), read.calls)
        self.assertIn(("bits", ()), read.calls)

    def test_abi_is_fetched_only_when_not_given(self):
        miner, explorer, read, flow = make(solver=FakeSolver([found(5), found(5)]))
        miner.run(CONTRACT)
        self.assertEqual(explorer.calls, [CONTRACT_CS])
        miner.run(CONTRACT, abi=ABI)
        self.assertEqual(explorer.calls, [CONTRACT_CS])

    def test_solver_gets_limits_and_progress(self):
        solver = FakeSolver([found(5)])
        read = FakeRead(
            challenge=[CH1], effectiveBits=[8], freeUsed=[0], workOf=work_of(CH1)
        )
        marker = lambda n: None
        miner = PowMint(
            FakeExplorer(), read, FakeFlow(), solver=solver,
            wallet=WALLET, max_seconds=77, progress=marker,
        )
        miner.run(CONTRACT)
        self.assertEqual(solver.calls[0]["max"], 77)
        self.assertIs(solver.calls[0]["progress"], marker)

    def test_free_used_false_is_accepted(self):
        miner, explorer, read, flow = make(
            solver=FakeSolver([found(5)]), freeUsed=[False]
        )
        self.assertEqual(miner.run(CONTRACT)["ket_qua"], "CHƯA GỬI")


class TestStopsBeforeMining(unittest.TestCase):
    def assert_stopped(self, solver, flow, out, text):
        self.assertEqual(out["ket_qua"], "DỪNG")
        self.assertIn(text, out["ly_do"])
        self.assertEqual(solver.calls, [])
        self.assertEqual(flow.calls, [])

    def run_with(self, **read_values):
        solver = FakeSolver([found(5)])
        miner, explorer, read, flow = make(solver=solver, **read_values)
        return solver, flow, miner.run(CONTRACT)

    def test_wallet_already_used_free_mint(self):
        for used in (1, True, "1", 3):
            solver, flow, out = self.run_with(freeUsed=[used])
            self.assert_stopped(solver, flow, out, "đã dùng lượt")

    def test_bits_too_high_or_zero(self):
        for bits in (MAX_SUPPORTED_BITS + 1, 64, 0):
            solver, flow, out = self.run_with(effectiveBits=[bits])
            self.assert_stopped(solver, flow, out, "Độ khó")

    def test_formula_mismatch(self):
        for wrong in ("0x" + "00" * 32, None, b"\x01" * 32):
            solver, flow, out = self.run_with(workOf=[wrong])
            self.assert_stopped(solver, flow, out, "Công thức")

    def test_challenge_too_large_does_not_crash(self):
        solver, flow, out = self.run_with(challenge=[2**256 + 5])
        self.assert_stopped(solver, flow, out, "Công thức")

    def test_not_a_pow_contract(self):
        solver = FakeSolver([found(5)])
        abi = [fn("mint", [], "nonpayable")]
        miner, explorer, read, flow = make(solver=solver, abi=abi)
        out = miner.run(CONTRACT)
        self.assertEqual(out["ket_qua"], "KHÔNG PHẢI POW")
        self.assertEqual(read.calls, [])
        self.assertEqual(solver.calls, [])
        self.assertEqual(flow.calls, [])

    def test_rpc_error_propagates(self):
        miner, explorer, read, flow = make(
            solver=FakeSolver([found(5)]), challenge=[RuntimeError("mat mang")]
        )
        with self.assertRaises(RuntimeError):
            miner.run(CONTRACT)
        self.assertEqual(flow.calls, [])


if __name__ == "__main__":
    unittest.main()
