import unittest

from web3 import Web3

from core.confirm import ConfirmationGate

CONTRACT = "0xbb4cdb9cbd36b01bd1cbaebf2de08d9173bc095c"
SENDER = "0x" + "1" * 40


class FakeClock:
    def __init__(self):
        self.t = 0.0

    def __call__(self):
        return self.t


def good_plan():
    return {
        "ok": True,
        "ham": "mint(uint256)",
        "tu_vi": SENDER,
        "gia_tri_wei": 10**15,
        "gas_du_kien": 50000,
        "phi_gas_bnb": "0.00015",
    }


class TestPrepare(unittest.TestCase):
    def setUp(self):
        self.clock = FakeClock()
        self.gate = ConfirmationGate(ttl_seconds=120, clock=self.clock)

    def test_prepare_returns_code_and_summary(self):
        result = self.gate.prepare(CONTRACT, good_plan())
        self.assertEqual(len(result["ma_xac_nhan"]), 6)
        self.assertEqual(result["ma_xac_nhan"], result["ma_xac_nhan"].upper())
        self.assertEqual(result["het_han_sau_giay"], 120)
        self.assertIn(Web3.to_checksum_address(CONTRACT), result["tom_tat"])
        self.assertIn("mint(uint256)", result["tom_tat"])
        self.assertIn("0.001 BNB", result["tom_tat"])

    def test_rejects_bad_contract(self):
        with self.assertRaises(ValueError):
            self.gate.prepare("abc", good_plan())

    def test_rejects_failed_simulation(self):
        plan = good_plan()
        plan["ok"] = False
        with self.assertRaises(ValueError):
            self.gate.prepare(CONTRACT, plan)

    def test_rejects_non_dict_plan(self):
        with self.assertRaises(ValueError):
            self.gate.prepare(CONTRACT, "khong phai dict")

    def test_rejects_missing_field(self):
        plan = good_plan()
        del plan["tu_vi"]
        with self.assertRaises(ValueError):
            self.gate.prepare(CONTRACT, plan)

    def test_rejects_negative_value(self):
        plan = good_plan()
        plan["gia_tri_wei"] = -1
        with self.assertRaises(ValueError):
            self.gate.prepare(CONTRACT, plan)

    def test_rejects_non_int_value(self):
        plan = good_plan()
        plan["gia_tri_wei"] = "1000"
        with self.assertRaises(ValueError):
            self.gate.prepa
