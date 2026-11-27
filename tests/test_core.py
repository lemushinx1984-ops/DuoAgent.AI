import unittest

from core.memory import AgentMemory
from core.permissions import Permissions
from core.security import AgentSecurity
from core.tools import ToolRegistry


class TestSecurity(unittest.TestCase):
    def test_strips_whitespace(self):
        self.assertEqual(AgentSecurity.validate_input("  xin chào  "), "xin chào")

    def test_rejects_empty(self):
        with self.assertRaises(ValueError):
            AgentSecurity.validate_input("   ")

    def test_rejects_non_string(self):
        with self.assertRaises(ValueError):
            AgentSecurity.validate_input(123)

    def test_rejects_too_long(self):
        with self.assertRaises(ValueError):
            AgentSecurity.validate_input("a" * (AgentSecurity.MAX_INPUT_LENGTH + 1))


class TestPermissions(unittest.TestCase):
    def test_defaults(self):
        p = Permissions()
        self.assertTrue(p.is_allowed("read"))
        self.assertTrue(p.is_allowed("analyze"))
        self.assertFalse(p.is_allowed("execute"))
        self.assertFalse(p.is_allowed("transfer"))

    def test_unknown_permission_denied(self):
        self.assertFalse(Permissions().is_allowed("abc"))

    def test_grant_and_revoke(self):
        p = Permissions()
        p.grant("execute")
        self.assertTrue(p.is_allowed("execute"))
        p.revoke("execute")
        self.assertFalse(p.is_allowed("execute"))

    def test_grant_unknown_raises(self):
        with self.assertRaises(ValueError):
            Permissions().grant("abc")


class TestTools(unittest.TestCase):
    def setUp(self):
        self.permissions = Permissions()
        self.registry = ToolRegistry(self.permissions)
        self.registry.register("cong", lambda a, b: a + b, "Cộng hai số")

    def test_list_tools(self):
        names = [t["name"] for t in self.registry.list_tools()]
        self.assertIn("cong", names)

    def test_execute_blocked_by_default(self):
        with self.assertRaises(PermissionError):
            self.registry.execute("cong", 1, 2)

    def test_execute_after_grant(self):
        self.permissions.grant("execute")
        self.assertEqual(self.registry.execute("cong", 1, 2), 3)

    def test_unknown_tool(self):
        with self.assertRaises(ValueError):
            self.registry.execute("khong_ton_tai")

    def test_duplicate_register(self):
        with self.assertRaises(ValueError):
            self.registry.register("cong", lambda: None)


class TestMemory(unittest.TestCase):
    def test_add_and_get_recent(self):
        m = AgentMemory()
        m.add("user", "a")
        m.add("assistant", "b")
        self.assertEqual(len(m.get_recent(10)), 2)
        self.assertEqual(m.get_recent(1)[0]["content"], "b")

    def test_max_items(self):
        m = AgentMemory(max_items=2)
        for i in range(5):
            m.add("user", str(i))
        self.assertEqual(len(m.get_recent(10)), 2)

    def test_clear(self):
        m = AgentMemory()
        m.add("user", "a")
        m.clear()
        self.assertEqual(m.get_recent(10), [])


if __name__ == "__main__":
    unittest.main()
