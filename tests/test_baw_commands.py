import unittest

from web3 import Web3

from core.baw import BawCommandBuilder

CONTRACT = "0xbb4cdb9cbd36b01bd1cbaebf2de08d9173bc095c"
SENDER = "0x" + "1" * 40
DATA = "0xa0712d68" + "0" * 63 + "1"


class TestPreviewCommand(unittest.TestCase):
    def test_full_command(self):
        cmd = BawCommandBuilder.preview_command(CONTRACT, SENDER, 10**15, DATA)
        self.assertEqual(
            cmd,
            [
                "baw", "contract-call", "preview",
                "--binanceChainId", "56",
                "--from", Web3.to_checksum_address(SENDER),
                "--to", Web3.to_checksum_address(CONTRACT),
                "--value", str(10**15),
                "--inputData", DATA,
                "--json",
            ],
        )

    def test_gas_limit_included_when_given(self):
        cmd = BawCommandBuilder.preview_command(
            CONTRACT, SENDER, 0, DATA, gas_limit=300000
        )
        self.assertEqual(cmd[cmd.index("--gasLimit") + 1], "300000")

    def test_no_gas_limit_by_default(self):
        cmd = BawCommandBuilder.preview_command(CONTRACT, SENDER, 0, DATA)
        self.assertNotIn("--gasLimit", cmd)

    def test_rejects_bad_contract(self):
        with self.assertRaises(ValueError):
            BawCommandBuilder.preview_command("abc", SENDER, 0, DATA)

    def test_rejects_bad_sender(self):
        with self.assertRaises(ValueError):
            BawCommandBuilder.preview_command(CONTRACT, "abc", 0, DATA)

    def test_rejects_negative_value(self):
        with self.assertRaises(ValueError):
            BawCommandBuilder.preview_command(CONTRACT, SENDER, -1, DATA)

    def test_rejects_non_int_value(self):
        with self.assertRaises(ValueError):
            BawCommandBuilder.preview_command(CONTRACT, SENDER, "1", DATA)

    def test_rejects_bad_calldata(self):
        for bad in ("123", "0x123", "0xZZ", 123, None):
            with self.assertRaises(ValueError):
                BawCommandBuilder.preview_command(CONTRACT, SENDER, 0, bad)

    def test_accepts_empty_calldata(self):
        cmd = BawCommandBuilder.preview_command(CONTRACT, SENDER, 0, "0x")
        self.assertEqual(cmd[cmd.index("--inputData") + 1], "0x")

    def test_rejects_gas_limit_out_of_range(self):
        for bad in (20999, 15000001, "300000"):
            with self.assertRaises(ValueError):
                BawCommandBuilder.preview_command(
                    CONTRACT, SENDER, 0, DATA, gas_limit=bad
                )


class TestExecuteCommand(unittest.TestCase):
    def test_valid_request_id(self):
        cmd = BawCommandBuilder.execute_command("abc-123_X")
        self.assertEqual(
            cmd,
            [
                "baw", "contract-call", "execute",
                "--requestId", "abc-123_X",
                "--json",
            ],
        )

    def test_rejects_unsafe_request_id(self):
        for bad in ("", "a b", "abc;rm -rf", "$(x)", "a" * 200, 123, None):
            with self.assertRaises(ValueError):
                BawCommandBuilder.execute_command(bad)


class TestShell(unittest.TestCase):
    def test_to_shell_quotes_spaces(self):
        self.assertEqual(BawCommandBuilder.to_shell(["echo", "a b"]), "echo 'a b'")

    def test_to_shell_plain_command(self):
        cmd = BawCommandBuilder.execute_command("abc123")
        self.assertEqual(
            BawCommandBuilder.to_shell(cmd),
            "baw contract-call execute --requestId abc123 --json",
        )


if __name__ == "__main__":
    unittest.main()
