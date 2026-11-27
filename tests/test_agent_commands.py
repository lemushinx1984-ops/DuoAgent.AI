import unittest
from unittest.mock import patch

from core.agent import DuoAgent
from core.storage import MemoryStorage


class TestAgentCommands(unittest.TestCase):
    def setUp(self):
        self.agent = DuoAgent()
        # Dùng bộ nhớ tạm trong RAM để kiểm thử không ghi file thật
        self.agent.memory.close()
        self.agent.memory = MemoryStorage(":memory:")

    def tearDown(self):
        self.agent.memory.close()

    def test_help_lists_tools(self):
        result = self.agent.ask("/help")
        self.assertIn("/bnb_balance", result)
        self.assertIn("/nft_info", result)

    def test_command_does_not_call_local_ai(self):
        with patch.object(self.agent.local_ai, "generate") as mock_generate:
            self.agent.ask("/help")
            mock_generate.assert_not_called()

    def test_command_not_saved_to_memory(self):
        self.agent.ask("/help")
        self.assertEqual(self.agent.memory.get_recent(10), [])

    def test_unknown_command_returns_error_text(self):
        result = self.agent.ask("/khong_ton_tai")
        self.assertTrue(result.startswith("Lỗi"))

    def test_bad_address_returns_error_text(self):
        result = self.agent.ask("/bnb_balance abc")
        self.assertTrue(result.startswith("Lỗi"))

    def test_permission_denied_returns_error_text(self):
        self.agent.permissions.revoke("read")
        result = self.agent.ask("/bnb_balance abc")
        self.assertTrue(result.startswith("Lỗi"))

    def test_normal_text_goes_to_local_ai_and_memory(self):
        with patch.object(
            self.agent.local_ai, "generate", return_value="Chào bạn"
        ) as mock_generate:
            result = self.agent.ask("Xin chào")
            mock_generate.assert_called_once()
        self.assertEqual(result, "Chào bạn")
        items = self.agent.memory.get_recent(10)
        self.assertEqual(len(items), 2)
        self.assertEqual(items[0]["role"], "user")
        self.assertEqual(items[1]["content"], "Chào bạn")

    def test_empty_input_rejected(self):
        with self.assertRaises(ValueError):
            self.agent.ask("   ")


if __name__ == "__main__":
    unittest.main()
