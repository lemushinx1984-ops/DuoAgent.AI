import unittest

from core.agent import DuoAgent


class TestDuoAgent(unittest.TestCase):
    def setUp(self):
        self.agent = DuoAgent()

    def tearDown(self):
        self.agent.memory.close()

    def test_read_tools_registered(self):
        names = [t["name"] for t in self.agent.tools.list_tools()]
        self.assertIn("bnb_balance", names)
        self.assertIn("is_contract", names)

    def test_tools_use_read_permission(self):
        for tool in self.agent.tools.list_tools():
            self.assertEqual(tool["permission"], "read")

    def test_dangerous_permissions_off(self):
        self.assertFalse(self.agent.permissions.is_allowed("execute"))
        self.assertFalse(self.agent.permissions.is_allowed("transfer"))

    def test_tool_rejects_bad_address(self):
        with self.assertRaises(ValueError):
            self.agent.tools.execute("bnb_balance", "abc")
        with self.assertRaises(ValueError):
            self.agent.tools.execute("is_contract", "abc")

    def test_tool_blocked_when_read_revoked(self):
        self.agent.permissions.revoke("read")
        with self.assertRaises(PermissionError):
            self.agent.tools.execute("bnb_balance", "abc")


if __name__ == "__main__":
    unittest.main()
