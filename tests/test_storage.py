import unittest

from core.storage import MemoryStorage


class TestMemoryStorage(unittest.TestCase):
    def setUp(self):
        self.storage = MemoryStorage(":memory:")

    def tearDown(self):
        self.storage.close()

    def test_add_and_get_recent(self):
        self.storage.add("user", "a")
        self.storage.add("assistant", "b")
        items = self.storage.get_recent(10)
        self.assertEqual(len(items), 2)
        self.assertEqual(items[0]["content"], "a")
        self.assertEqual(items[1]["role"], "assistant")

    def test_get_recent_limit(self):
        for i in range(5):
            self.storage.add("user", str(i))
        items = self.storage.get_recent(2)
        self.assertEqual([i["content"] for i in items], ["3", "4"])

    def test_get_recent_zero(self):
        self.storage.add("user", "a")
        self.assertEqual(self.storage.get_recent(0), [])

    def test_clear(self):
        self.storage.add("user", "a")
        self.storage.clear()
        self.assertEqual(self.storage.get_recent(10), [])


if __name__ == "__main__":
    unittest.main()
