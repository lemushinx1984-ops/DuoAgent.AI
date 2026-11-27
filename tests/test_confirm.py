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
            self.gate.prepare(CONTRACT, plan)

    def test_two_codes_are_different(self):
        a = self.gate.prepare(CONTRACT, good_plan())["ma_xac_nhan"]
        b = self.gate.prepare(CONTRACT, good_plan())["ma_xac_nhan"]
        self.assertNotEqual(a, b)


class TestConfirm(unittest.TestCase):
    def setUp(self):
        self.clock = FakeClock()
        self.gate = ConfirmationGate(ttl_seconds=120, clock=self.clock)

    def test_correct_code_returns_plan(self):
        code = self.gate.prepare(CONTRACT, good_plan())["ma_xac_nhan"]
        result = self.gate.confirm(code)
        self.assertEqual(result["contract"], Web3.to_checksum_address(CONTRACT))
        self.assertEqual(result["plan"]["ham"], "mint(uint256)")
        self.assertEqual(result["plan"]["gia_tri_wei"], 10**15)

    def test_code_accepts_lowercase_and_spaces(self):
        code = self.gate.prepare(CONTRACT, good_plan())["ma_xac_nhan"]
        result = self.gate.confirm(f"  {code.lower()}  ")
        self.assertEqual(result["plan"]["ham"], "mint(uint256)")

    def test_wrong_code_rejected(self):
        self.gate.prepare(CONTRACT, good_plan())
        with self.assertRaises(ValueError):
            self.gate.confirm("SAI123")

    def test_wrong_code_does_not_consume_real_code(self):
        code = self.gate.prepare(CONTRACT, good_plan())["ma_xac_nhan"]
        with self.assertRaises(ValueError):
            self.gate.confirm("SAI123")
        self.assertEqual(self.gate.confirm(code)["plan"]["ham"], "mint(uint256)")

    def test_non_string_code_rejected(self):
        with self.assertRaises(ValueError):
            self.gate.confirm(123456)

    def test_code_is_single_use(self):
        code = self.gate.prepare(CONTRACT, good_plan())["ma_xac_nhan"]
        self.gate.confirm(code)
        with self.assertRaises(ValueError):
            self.gate.confirm(code)

    def test_code_works_just_before_expiry(self):
        code = self.gate.prepare(CONTRACT, good_plan())["ma_xac_nhan"]
        self.clock.t = 119
        self.assertEqual(self.gate.confirm(code)["plan"]["ham"], "mint(uint256)")

    def test_code_expires(self):
        code = self.gate.prepare(CONTRACT, good_plan())["ma_xac_nhan"]
        self.clock.t = 121
        with self.assertRaises(ValueError):
            self.gate.confirm(code)

    def test_code_expires_exactly_at_ttl(self):
        code = self.gate.prepare(CONTRACT, good_plan())["ma_xac_nhan"]
        self.clock.t = 120
        with self.assertRaises(ValueError):
            self.gate.confirm(code)

    def test_expired_codes_are_purged(self):
        self.gate.prepare(CONTRACT, good_plan())
        self.clock.t = 500
        self.gate.prepare(CONTRACT, good_plan())
        self.assertEqual(len(self.gate._pending), 1)

    def test_two_pending_codes_are_independent(self):
        plan_a = good_plan()
        plan_b = good_plan()
        plan_b["gia_tri_wei"] = 2 * 10**15
        code_a = self.gate.prepare(CONTRACT, plan_a)["ma_xac_nhan"]
        code_b = self.gate.prepare(CONTRACT, plan_b)["ma_xac_nhan"]
        self.assertEqual(self.gate.confirm(code_b)["plan"]["gia_tri_wei"], 2 * 10**15)
        self.assertEqual(self.gate.confirm(code_a)["plan"]["gia_tri_wei"], 10**15)

    def test_plan_changes_after_prepare_do_not_leak(self):
        plan = good_plan()
        code = self.gate.prepare(CONTRACT, plan)["ma_xac_nhan"]
        plan["gia_tri_wei"] = 999
        self.assertEqual(self.gate.confirm(code)["plan"]["gia_tri_wei"], 10**15)


if __name__ == "__main__":
    unittest.main()
