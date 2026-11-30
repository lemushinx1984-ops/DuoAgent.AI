import unittest
from unittest.mock import patch

from core.powmint import PowMint
from powmint_fakes import (
    CH1,
    CH2,
    CH3,
    CH4,
    CONTRACT,
    WALLET,
    FakeExplorer,
    FakeFlow,
    FakeRead,
    FakeSolver,
    found,
    make,
    work_of,
)


class TestChangingState(unittest.TestCase):
    def test_timeout_stops_without_flow(self):
        result = {"ket_qua": "HẾT THỜI GIAN", "so_lan_thu": 60, "giay": 5.0}
        miner, explorer, read, flow = make(solver=FakeSolver([result]))
        out = miner.run(CONTRACT)
        self.assertEqual(out["ket_qua"], "DỪNG")
        self.assertIn("Hết thời gian", out["ly_do"])
        self.assertEqual((out["so_lan_thu"], out["giay"]), (60, 5.0))
        self.assertEqual(flow.calls, [])

    def test_challenge_change_triggers_new_mining(self):
        solver = FakeSolver([found(11), found(22)])
        miner, explorer, read, flow = make(solver=solver, challenge=[CH1, CH2, CH2])
        miner.run(CONTRACT)
        self.assertEqual([c["challenge"] for c in solver.calls], [CH1, CH2])
        self.assertEqual(flow.calls[0][3], (22,))

    def test_higher_bits_trigger_new_mining(self):
        solver = FakeSolver([found(11), found(22)])
        miner, explorer, read, flow = make(solver=solver, effectiveBits=[8, 9, 9])
        out = miner.run(CONTRACT)
        self.assertEqual([c["bits"] for c in solver.calls], [8, 9])
        self.assertEqual(flow.calls[0][3], (22,))
        self.assertIn("9 bit", out["pow"])

    def test_lower_bits_are_accepted(self):
        solver = FakeSolver([found(11)])
        miner, explorer, read, flow = make(solver=solver, effectiveBits=[8, 7])
        out = miner.run(CONTRACT)
        self.assertEqual(len(solver.calls), 1)
        self.assertEqual(flow.calls[0][3], (11,))
        self.assertIn("8 bit", out["pow"])

    def test_never_stable_gives_up(self):
        solver = FakeSolver([found(1), found(2), found(3)])
        miner, explorer, read, flow = make(
            solver=solver, challenge=[CH1, CH2, CH3, CH4]
        )
        out = miner.run(CONTRACT)
        self.assertEqual(out["ket_qua"], "DỪNG")
        self.assertIn("đổi liên tục", out["ly_do"])
        self.assertEqual(len(solver.calls), 3)
        self.assertEqual(flow.calls, [])

    def test_bits_going_out_of_range_stops(self):
        solver = FakeSolver([found(1), found(2)])
        miner, explorer, read, flow = make(solver=solver, effectiveBits=[8, 64])
        out = miner.run(CONTRACT)
        self.assertEqual(out["ket_qua"], "DỪNG")
        self.assertIn("ngoài khả năng", out["ly_do"])
        self.assertEqual(len(solver.calls), 1)
        self.assertEqual(flow.calls, [])


class TestWalletAndContract(unittest.TestCase):
    def test_missing_wallet_raises_before_anything(self):
        explorer = FakeExplorer()
        miner = PowMint(explorer, FakeRead(), FakeFlow(), wallet=None)
        with patch("core.powmint.settings.wallet_address", ""):
            with self.assertRaises(ValueError):
                miner.run(CONTRACT)
        self.assertEqual(explorer.calls, [])

    def test_wallet_from_settings(self):
        read = FakeRead(
            challenge=[CH1], effectiveBits=[8], freeUsed=[0], workOf=work_of(CH1)
        )
        miner = PowMint(
            FakeExplorer(), read, FakeFlow(), solver=FakeSolver([found(5)]), wallet=None
        )
        with patch("core.powmint.settings.wallet_address", WALLET):
            self.assertEqual(miner.run(CONTRACT)["ket_qua"], "CHƯA GỬI")

    def test_bad_wallet_or_contract_raises(self):
        explorer = FakeExplorer()
        with self.assertRaises(ValueError):
            PowMint(explorer, FakeRead(), FakeFlow(), wallet="abc").run(CONTRACT)
        with self.assertRaises(ValueError):
            PowMint(explorer, FakeRead(), FakeFlow(), wallet=WALLET).run("abc")
        self.assertEqual(explorer.calls, [])


if __name__ == "__main__":
    unittest.main()
