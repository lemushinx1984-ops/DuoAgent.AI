import json
import os
import unittest

from core.baw import BawCommandBuilder
from core.runner import BawRunner

CONTRACT = "0x69b0b5756671680766d232eb4b0f39a34be5d852"
SENDER = "0xb85658e029A9a4c89511Dda4C71c511Af328A28F"


def good_preview(request_id):
    return json.dumps(
        {"success": True, "data": {"requestId": request_id, "parsedTx": {}}}
    )


EXECUTED = json.dumps(
    {
        "success": True,
        "data": {"orderId": "1", "status": "BROADCASTED", "txHash": "0xabc"},
    }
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
        return Done(self.outputs.pop(0))


def preview_cmd():
    return BawCommandBuilder.preview_command(CONTRACT, SENDER, 0, "0x8ab53447")


class TestExecute(unittest.TestCase):
    def test_unknown_request_id_is_blocked(self):
        fake = FakeRun([EXECUTED])
        with self.assertRaises(PermissionError):
            BawRunner(run=fake).run_execute("abc123def456")
        self.assertEqual(fake.calls, [])

    def test_execute_after_preview_runs_exact_command(self):
        fake = FakeRun([good_preview("req1"), EXECUTED])
        runner = BawRunner(run=fake)
        runner.run_preview(preview_cmd())
        result = runner.run_execute("req1")
        self.assertEqual(
            fake.calls[1][0],
            ["baw", "contract-call", "execute", "--requestId", "req1", "--json"],
        )
        self.assertIs(fake.calls[1][1]["shell"], False)
        self.assertEqual(result["data"]["status"], "BROADCASTED")

    def test_request_id_is_single_use(self):
        fake = FakeRun([good_preview("req1"), EXECUTED, EXECUTED])
        runner = BawRunner(run=fake)
        runner.run_preview(preview_cmd())
        runner.run_execute("req1")
        with self.assertRaises(PermissionError):
            runner.run_execute("req1")
        self.assertEqual(len(fake.calls), 2)

    def test_failed_preview_gives_no_request_id(self):
        failed = json.dumps({"success": False, "error": {"message": "loi"}})
        fake = FakeRun([failed, EXECUTED])
        runner = BawRunner(run=fake)
        runner.run_preview(preview_cmd())
        with self.assertRaises(PermissionError):
            runner.run_execute("req1")

    def test_wrong_request_id_is_blocked(self):
        fake = FakeRun([good_preview("req1"), EXECUTED])
        runner = BawRunner(run=fake)
        runner.run_preview(preview_cmd())
        with self.assertRaises(PermissionError):
            runner.run_execute("req2")
        self.assertEqual(len(fake.calls), 1)

    def test_two_previews_are_independent(self):
        fake = FakeRun([good_preview("reqA"), good_preview("reqB"), EXECUTED])
        runner = BawRunner(run=fake)
        runner.run_preview(preview_cmd())
        runner.run_preview(preview_cmd())
        runner.run_execute("reqB")
        with self.assertRaises(PermissionError):
            runner.run_execute("reqB")
        fake.outputs.append(EXECUTED)
        runner.run_execute("reqA")

    def test_bad_format_request_id_raises_value_error(self):
        fake = FakeRun([EXECUTED])
        runner = BawRunner(run=fake)
        for bad in ("", "a b", "x;rm -rf", 123, None):
            with self.assertRaises(ValueError):
                runner.run_execute(bad)
        self.assertEqual(fake.calls, [])


class TestSourceSafety(unittest.TestCase):
    def test_runner_never_uses_shell(self):
        here = os.path.dirname(os.path.abspath(__file__))
        path = os.path.join(here, "..", "core", "runner.py")
        with open(path, encoding="utf-8") as f:
            source = f.read()
        for word in ("shell=True", "os.system", "os.popen", "Popen"):
            self.assertNotIn(word, source)


if __name__ == "__main__":
    unittest.main()
