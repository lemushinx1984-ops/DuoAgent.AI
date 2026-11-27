import unittest
from decimal import Decimal
from unittest.mock import MagicMock

from web3 import Web3

from core.simulator import TxSimulator

CONTRACT = "0xbb4cdb9cbd36b01bd1cbaebf2de08d9173bc095c"
SENDER = "0x" + "1" * 40

ABI = [
    {
        "type": "function",
        "name": "mint",
        "stateMutability": "payable",
        "inputs": [{"name": "count", "type": "uint256"}],
        "outputs": [],
    },
    {
        "type": "function",
        "name": "setPaused",
        "stateMutability": "nonpayable",
        "inputs": [{"name": "paused", "type": "bool"}],
        "outputs": [],
    },
    {
        "type": "function",
        "name": "price",
        "stateMutability": "view",
        "inputs": [],
        "outputs": [{"name": "", "type": "uint256"}],
    },
    {
        "type": "function",
        "name": "dup",
        "stateMutability": "nonpayable",
        "inputs": [{"name": "a", "type": "uint256"}],
        "outputs": [],
    },
    {
        "type": "function",
        "name": "dup",
        "stateMutability": "nonpayable",
        "inputs": [{"name": "a", "type": "address"}],
        "outputs": [],
    },
]


def make_mock_simulator(gas=50000, gas_price=3_000_000_000):
    sim = TxSimulator("http://127.0.0.1:9")
    w3 = MagicMock()
    w3.eth.gas_price = gas_price
    fn = w3.eth.contract.return_value.get_function_by_signature.return_value.return_value
    fn.estimate_gas.return_value = gas
    sim._w3 = w3
    return sim, w3, fn


class TestValidation(unittest.TestCase):
    def setUp(self):
        # Cổng 9 không có dịch vụ nào nên mọi lệnh gọi mạng đều thất bại ngay
        self.sim = TxSimulator("http://127.0.0.1:9")

    def test_rejects_bad_contract(self):
        with self.assertRaises(ValueError):
            self.sim.simulate("abc", ABI, "mint", [1], SENDER)

    def test_rejects_bad_sender(self):
        with self.assertRaises(ValueError):
            self.sim.simulate(CONTRACT, ABI, "mint", [1], "abc")

    def test_rejects_negative_value(self):
        with self.assertRaises(ValueError):
            self.sim.simulate(CONTRACT, ABI, "mint", [1], SENDER, value_wei=-1)

    def test_rejects_non_int_value(self):
        with self.assertRaises(ValueError):
            self.sim.simulate(CONTRACT, ABI, "mint", [1], SENDER, value_wei="1")

    def test_rejects_unknown_function(self):
        with self.assertRaises(ValueError):
            self.sim.simulate(CONTRACT, ABI, "khong_co", [], SENDER)

    def test_rejects_wrong_arg_count(self):
        with self.assertRaises(ValueError):
            self.sim.simulate(CONTRACT, ABI, "mint", [1, 2], SENDER)

    def test_rejects_read_only_function(self):
        with self.assertRaises(ValueError):
            self.sim.simulate(CONTRACT, ABI, "price", [], SENDER)

    def test_rejects_value_on_non_payable(self):
        with self.assertRaises(ValueError):
            self.sim.simulate(CONTRACT, ABI, "setPaused", [True], SENDER, value_wei=5)

    def test_rejects_ambiguous_function(self):
        with self.assertRaises(ValueError):
            self.sim.simulate(CONTRACT, ABI, "dup", [1], SENDER)

    def test_network_down_returns_failure_not_crash(self):
        result = self.sim.simulate(CONTRACT, ABI, "mint", [1], SENDER, value_wei=1000)
        self.assertFalse(result["ok"])
        self.assertIn("ly_do", result)


class TestSimulationResult(unittest.TestCase):
    def test_success_reports_gas_and_cost(self):
        sim, w3, fn = make_mock_simulator(gas=50000, gas_price=3_000_000_000)
        result = sim.simulate(CONTRACT, ABI, "mint", [2], SENDER, value_wei=1000)
        self.assertTrue(result["ok"])
        self.assertEqual(result["gas_du_kien"], 50000)
        self.assertEqual(Decimal(result["phi_gas_bnb"]), Decimal("0.00015"))
        self.assertEqual(result["tu_vi"], Web3.to_checksum_address(SENDER))
        self.assertEqual(result["gia_tri_wei"], 1000)

    def test_call_receives_sender_and_value(self):
        sim, w3, fn = make_mock_simulator()
        sim.simulate(CONTRACT, ABI, "mint", [2], SENDER, value_wei=1000)
        fn.call.assert_called_once_with(
            {"from": Web3.to_checksum_address(SENDER), "value": 1000}
        )

    def test_revert_reports_reason(self):
        sim, w3, fn = make_mock_simulator()
        fn.call.side_effect = Exception("execution reverted: khong du dieu kien")
        result = sim.simulate(CONTRACT, ABI, "mint", [1], SENDER, value_wei=1000)
        self.assertFalse(result["ok"])
        self.assertIn("reverted", result["ly_do"])
        self.assertNotIn("gas_du_kien", result)

    def test_never_sends_a_transaction(self):
        sim, w3, fn = make_mock_simulator()
        sim.simulate(CONTRACT, ABI, "mint", [1], SENDER, value_wei=1000)
        w3.eth.send_transaction.assert_not_called()
        w3.eth.send_raw_transaction.assert_not_called()
        w3.eth.account.sign_transaction.assert_not_called()


if __name__ == "__main__":
    unittest.main()
