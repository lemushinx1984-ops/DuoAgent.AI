import hashlib
import os
import unittest
from unittest.mock import patch

from core.pow import MAX_SUPPORTED_BITS, PowSolver, meets_difficulty, pow_hash

CHALLENGE = (
    71157992383336438734999303203529179775169131031248340470008824278602987354108
)
WALLET = "0xb85658e029a9a4c89511dda4c71c511af328a28f"
WALLET_CHECKSUM = "0xb85658e029A9a4c89511Dda4C71c511Af328A28F"
HASH_NONCE_0 = "436a963929c92dbfb82bebeecdf55e8a3fe1d7b7abc1c1332a548f8937885b43"
HASH_NONCE_SOLVED = "00000d8897babc2d94510fa1e7989386cbfc2bf0f1fd116b3d0e380e4338dfbe"
SOLVED_NONCE = 3161396


class TestRealVectors(unittest.TestCase):
    def test_nonce_zero_matches_contract_workof(self):
        self.assertEqual(pow_hash(CHALLENGE, WALLET, 0).hex(), HASH_NONCE_0)

    def test_solved_nonce_matches_report(self):
        digest = pow_hash(CHALLENGE, WALLET, SOLVED_NONCE)
        self.assertEqual(digest.hex(), HASH_NONCE_SOLVED)

    def test_wallet_case_does_not_matter(self):
        self.assertEqual(
            pow_hash(CHALLENGE, WALLET_CHECKSUM, SOLVED_NONCE).hex(), HASH_NONCE_SOLVED
        )

    def test_it_is_keccak_not_nist_sha3(self):
        data = (
            CHALLENGE.to_bytes(32, "big")
            + bytes.fromhex(WALLET[2:])
            + (0).to_bytes(32, "big")
        )
        self.assertNotEqual(hashlib.sha3_256(data).hexdigest(), HASH_NONCE_0)

    def test_solved_hash_has_exactly_twenty_leading_zero_bits(self):
        digest = pow_hash(CHALLENGE, WALLET, SOLVED_NONCE)
        self.assertTrue(meets_difficulty(digest, 20))
        self.assertFalse(meets_difficulty(digest, 21))

    def test_nonce_zero_does_not_meet_twenty_bits(self):
        self.assertFalse(meets_difficulty(pow_hash(CHALLENGE, WALLET, 0), 20))


class TestMeetsDifficulty(unittest.TestCase):
    def test_extremes(self):
        self.assertTrue(meets_difficulty(bytes(32), 256))
        self.assertFalse(meets_difficulty(b"\xff" * 32, 1))
        self.assertTrue(meets_difficulty(b"\x7f" + b"\xff" * 31, 1))
        self.assertFalse(meets_difficulty(b"\x7f" + b"\xff" * 31, 2))

    def test_bad_bits(self):
        for bad in (0, 257, -1, "20", True, None):
            with self.assertRaises(ValueError):
                meets_difficulty(bytes(32), bad)


class TestPowHashValidation(unittest.TestCase):
    def test_bad_challenge(self):
        for bad in (-1, 2**256, "1", True, None):
            with self.assertRaises(ValueError):
                pow_hash(bad, WALLET, 0)

    def test_bad_nonce(self):
        for bad in (-1, 2**256, "1", True, None):
            with self.assertRaises(ValueError):
                pow_hash(CHALLENGE, WALLET, bad)

    def test_bad_wallet(self):
        for bad in ("abc", "0x123", None, 5):
            with self.assertRaises(ValueError):
                pow_hash(CHALLENGE, bad, 0)


class TestSolver(unittest.TestCase):
    def test_finds_known_nonce_from_nearby_start(self):
        result = PowSolver().solve(CHALLENGE, WALLET, 20, start=SOLVED_NONCE - 6)
        self.assertEqual(result["ket_qua"], "TÌM THẤY")
        self.assertEqual(result["nonce"], SOLVED_NONCE)
        self.assertEqual(result["hash"], HASH_NONCE_SOLVED)
        self.assertEqual(result["so_lan_thu"], 7)

    def test_low_difficulty_result_is_valid_and_first(self):
        result = PowSolver().solve(CHALLENGE, WALLET, 8)
        nonce = result["nonce"]
        self.assertTrue(meets_difficulty(pow_hash(CHALLENGE, WALLET, nonce), 8))
        self.assertEqual(result["hash"], pow_hash(CHALLENGE, WALLET, nonce).hex())
        for smaller in range(nonce):
            self.assertFalse(
                meets_difficulty(pow_hash(CHALLENGE, WALLET, smaller), 8)
            )
        self.assertEqual(result["so_lan_thu"], nonce + 1)

    def test_progress_is_reported_on_schedule(self):
        calls = []
        with patch("core.pow.PROGRESS_EVERY", 100):
            result = PowSolver().solve(CHALLENGE, WALLET, 10, progress=calls.append)
        failures = result["so_lan_thu"] - 1
        self.assertEqual(calls, list(range(100, failures + 1, 100)))

    def test_gives_up_after_time_limit(self):
        ticks = iter(range(0, 100000))
        solver = PowSolver(clock=lambda: next(ticks))
        with patch("core.pow.CLOCK_EVERY", 10):
            result = solver.solve(CHALLENGE, WALLET, 40, max_seconds=5)
        self.assertEqual(result["ket_qua"], "HẾT THỜI GIAN")
        self.assertNotIn("nonce", result)
        self.assertEqual(result["so_lan_thu"] % 10, 0)
        self.assertIn("ghi_chu", result)


class TestSolverValidation(unittest.TestCase):
    def assert_rejected(self, **overrides):
        args = {"challenge": CHALLENGE, "wallet": WALLET, "bits": 8}
        args.update(overrides)
        with self.assertRaises(ValueError):
            PowSolver().solve(**args)

    def test_bad_challenge(self):
        for bad in (-1, 2**256, "1", True, None):
            self.assert_rejected(challenge=bad)

    def test_bad_wallet(self):
        for bad in ("abc", None, 5):
            self.assert_rejected(wallet=bad)

    def test_bad_bits(self):
        for bad in (0, -1, MAX_SUPPORTED_BITS + 1, "20", True, None):
            self.assert_rejected(bits=bad)

    def test_bad_max_seconds(self):
        for bad in (0, -5, 3601, "300", True):
            self.assert_rejected(max_seconds=bad)

    def test_bad_start(self):
        for bad in (-1, 2**255, "0", True):
            self.assert_rejected(start=bad)

        def test_validation_happens_before_any_hashing(self):
        with patch("core.pow.keccak") as hasher:
            self.assert_rejected(bits=0)
        hasher.new.assert_not_called()


class TestSourceSafety(unittest.TestCase):
    def test_module_does_no_network_or_signing(self):
        here = os.path.dirname(os.path.abspath(__file__))
        path = os.path.join(here, "..", "core", "pow.py")
        with open(path, encoding="utf-8") as f:
            source = f.read()
        for word in (
            "web3",
            "httpx",
            "requests",
            "socket",
            "subprocess",
            "send_transaction",
            "sign_transaction",
        ):
            self.assertNotIn(word, source)


if __name__ == "__main__":
    unittest.main()
