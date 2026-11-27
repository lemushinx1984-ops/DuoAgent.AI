import unittest
from unittest.mock import MagicMock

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
]

RAW_FUNDS = (
    "err: insufficient funds for gas * price + value: address 0xabc "
    "have 977139234566038 want 1000000000000000 (supplied gas 550000000)"
)


def make_failing_simulator(message: str):
    sim = TxSimulator("http://127.0.0.1:9")
    w3 = MagicMock()
    fn = w3.eth.contract.return_value.get_function_by_signature.return_value.return_value
    fn.call.side_effect = Exception(message)
    sim._w3 = w3
    return sim


class TestExplain(unittest.TestCase):
    def test_insufficient_funds_with_numbers(self):
        text = TxSimulator._explain(RAW_FUNDS)
        self.assertIn("Thiếu BNB", text)
        self.assertIn("0.000977139234566038", text)
        self.assertIn("0.001", text)

    def test_insufficient_funds_without_numbers(self):
        text = TxSimulator._explain("insufficient funds")
        self.assertIn("Thiếu BNB", text)

    def test_execution_reverted(self):
        text = TxSimulator._explain("execution reverted: khong du dieu kien")
        self.assertIn("từ chối", text)

    def test_unknown_error(self):
        text = TxSimulator._explain("loi la hoan toan")
        self.assertIn("ly_do", text)


class TestSimulateFailureFields(unittest.TestCase):
    def test_failure_has_both_explanation_and_raw_reason(self):
        sim = make_failing_simulator(RAW_FUNDS)
        result = sim.simulate(CONTRACT, ABI, "mint", [1], SENDER, value_wei=10**15)
        self.assertFalse(result["ok"])
        self.assertIn("Thiếu BNB", result["giai_thich"])
        self.assertIn("insufficient funds", result["ly_do"])

    def test_revert_failure_explained(self):
        sim = make_failing_simulator("execution reverted: khong hop le")
        result = sim.simulate(CONTRACT, ABI, "mint", [1], SENDER, value_wei=10**15)
        self.assertFalse(result["ok"])
        self.assertIn("từ chối", result["giai_thich"])


if __name__ == "__main__":
    unittest.main()
