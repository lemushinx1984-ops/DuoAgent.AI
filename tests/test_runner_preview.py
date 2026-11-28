import json
import subprocess
import unittest

from core.baw import BawCommandBuilder
from core.runner import BawRunner

CONTRACT = "0x69b0b5756671680766d232eb4b0f39a34be5d852"
SENDER = "0xb85658e029A9a4c89511Dda4C71c511Af328A28F"
GOOD_PREVIEW = json.dumps(
    {"success": True, "data": {"requestId": "abc123def456", "parsedTx": {}}}
)


class Done:
    def __init__(self, stdout):
        self.stdout = stdout
        self.returncode = 0


class FakeRun:
    def __init__(self, outputs):
        self.outputs = list(outputs)
        self.calls = []

    def __call__(self, cmd, **kwargs):
        self.calls.append((cmd, kwargs))
        out = self.outputs.pop(0)
        if isinstance(out, Exception):
            raise out
        return Done(out)


def preview_cmd(gas_limit=None):
    return BawCommandBuilder.preview_command(
        CONTRACT, SENDER, 0, "0x8ab53447", gas_limit=gas_limit
    )


class TestPreviewRuns(unittest.TestCase):
    def test_runs_without_shell_and_with_timeout(self):
        fake = FakeRun([GOOD_PREVIEW])
        BawRunner(run=fake).run_preview(preview_cmd())
        cmd, kwargs = fake.calls[0]
        self.assertEqual(cmd, preview_cmd())
        self.assertIs(kwargs["shell"], False)
        self.assertTrue(kwargs["capture_output"])
        self.assertEqual(kwargs["timeout"], 90)

    def test_returns_parsed_json(self):
        fake = FakeRun([GOOD_PREVIEW])
        result = BawRunner(run=fake).run_preview(preview_cmd())
        self.assertIs(result["success"], True)
        self.assertEqual(result["data"]["requestId"], "abc123def456")

    def test_gas_limit_flag_is_allowed(self):
        fake = FakeRun([GOOD_PREVIEW])
        BawRunner(run=fake).run_preview(preview_cmd(gas_limit=300000))
        self.assertEqual(len(fake.calls), 1)

    def test_failed_preview_returns_error_json(self):
        failed = json.dumps({"success": False, "error": {"message": "wrong price"}})
        fake = FakeRun([failed])
        result = BawRunner(run=fake).run_preview(preview_cmd())
        self.assertIs(result["success"], False)


class TestPreviewBlocked(unittest.TestCase):
    def assert_blocked(self, cmd):
        fake = FakeRun([GOOD_PREVIEW])
        with self.assertRaises(ValueError):
            BawRunner(run=fake).run_preview(cmd)
        self.assertEqual(fake.calls, [])

    def test_rejects_non_list(self):
        self.assert_blocked("baw contract-call preview --json")

    def test_rejects_non_string_items(self):
        self.assert_blocked(["baw", "contract-call", "preview", 1, "--json"])

    def test_rejects_other_baw_commands(self):
        self.assert_blocked(["baw", "auth", "signout", "--json"])

    def test_rejects_other_programs(self):
        self.assert_blocked(["rm", "-rf", "/"])

    def test_rejects_execute_as_preview(self):
        self.assert_blocked(["baw", "contract-call", "execute", "--json"])

    def test_rejects_unknown_flag(self):
        cmd = preview_cmd()
        cmd.insert(3, "--exec")
        self.assert_blocked(cmd)

    def test_rejects_missing_json(self):
        cmd = preview_cmd()
        cmd.remove("--json")
        self.assert_blocked(cmd)

    def test_rejects_flag_without_value(self):
        self.assert_blocked(["baw", "contract-call", "preview", "--from"])


class TestPreviewErrors(unittest.TestCase):
    def test_baw_not_found(self):
        fake = FakeRun([FileNotFoundError()])
        with self.assertRaises(RuntimeError):
            BawRunner(run=fake).run_preview(preview_cmd())

    def test_timeout(self):
        fake = FakeRun([subprocess.TimeoutExpired(cmd="baw", timeout=1)])
        with self.assertRaises(RuntimeError):
            BawRunner(run=fake).run_preview(preview_cmd())

    def test_empty_output(self):
        fake = FakeRun(["   "])
        with self.assertRaises(RuntimeError):
            BawRunner(run=fake).run_preview(preview_cmd())

    def test_non_json_output(self):
        fake = FakeRun(["day khong phai json"])
        with self.assertRaises(ValueError):
            BawRunner(run=fake).run_preview(preview_cmd())


if __name__ == "__main__":
    unittest.main()
