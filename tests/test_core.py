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
        self.permissions =
