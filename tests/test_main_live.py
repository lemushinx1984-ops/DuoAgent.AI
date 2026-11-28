import unittest

from core.permissions import Permissions
from main import enable_live


class FakeAgent:
    def __init__(self):
        self.permissions = Permissions()


class TestEnableLive(unittest.TestCase):
    def test_exact_live_enables_execute(self):
        agent = FakeAgent()
        self.assertTrue(enable_live(agent, ask=lambda _: "LIVE"))
        self.assertTrue(agent.permissions.is_allowed("execute"))

    def test_live_with_spaces_enables(self):
        agent = FakeAgent()
        self.assertTrue(enable_live(agent, ask=lambda _: "  LIVE  "))

    def test_anything_else_keeps_execute_off(self):
        for answer in ("live", "Live", "YES", "", "LIVE!", "có"):
            agent = FakeAgent()
            result = enable_live(agent, ask=lambda _, a=answer: a)
            self.assertFalse(result, answer)
            self.assertFalse(agent.permissions.is_allowed("execute"), answer)

    def test_eof_keeps_execute_off(self):
        def raise_eof(_):
            raise EOFError

        agent = FakeAgent()
        self.assertFalse(enable_live(agent, ask=raise_eof))
        self.assertFalse(agent.permissions.is_allowed("execute"))

    def test_keyboard_interrupt_keeps_execute_off(self):
        def raise_interrupt(_):
            raise KeyboardInterrupt

        agent = FakeAgent()
        self.assertFalse(enable_live(agent, ask=raise_interrupt))
        self.assertFalse(agent.permissions.is_allowed("execute"))

    def test_transfer_is_never_enabled(self):
        agent = FakeAgent()
        enable_live(agent, ask=lambda _: "LIVE")
        self.assertFalse(agent.permissions.is_allowed("transfer"))


if __name__ == "__main__":
    unittest.main()
