import unittest

from core.commands import CommandRouter
from core.permissions import Permissions
from core.tools import ToolRegistry


class TestCommandRouter(unittest.TestCase):
    def setUp(self):
        self.permissions = Permissions()
        self.tools = ToolRegistry(self.permissions)
        self.tools.register("cong", lambda a, b: a + b, "Cộng hai số", "read")
        self.tools.register("nguy_hiem", lambda: "ok", "Cần quyền execute", "execute")
        self.router = CommandRouter(self.tools)

    def test_is_command(self):
        self.assertTrue(CommandRouter.is_command("/help"))
        self.assertTrue(CommandRouter.is_command("  /cong 1 2"))
        self.assertFalse(CommandRouter.is_command("xin chào"))
        self.assertFalse(CommandRouter.is_command(123))

    def test_help_lists_tools(self):
        result = self.router.run("/help")
        names = [t["name"] for t in result]
        self.assertIn("cong", names)

    def test_run_tool_with_int_args(self):
        self.assertEqual(self.router.run("/cong 1 2"), 3)

    def test_run_tool_with_text_args(self):
        self.tools.register("noi", lambda a, b: a + b, "Nối chuỗi", "read")
        self.assertEqual(self.router.run("/noi xin chao"), "xinchao")

    def test_unknown_command(self):
        with self.assertRaises(ValueError):
            self.router.run("/khong_ton_tai")

    def test_requires_slash(self):
        with self.assertRaises(ValueError):
            self.router.run("cong 1 2")

    def test_empty_command(self):
        with self.assertRaises(ValueError):
            self.router.run("/")

    def test_empty_input(self):
        with self.assertRaises(ValueError):
            self.router.run("   ")

    def test_dangerous_tool_blocked_by_default(self):
        with self.assertRaises(PermissionError):
            self.router.run("/nguy_hiem")

    def test_dangerous_tool_after_grant(self):
        self.permissions.grant("execute")
        self.assertEqual(self.router.run("/nguy_hiem"), "ok")


if __name__ == "__main__":
    unittest.main()
