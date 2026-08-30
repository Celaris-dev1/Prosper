import unittest
from persistence_layer.db import Database

class TestDB(unittest.TestCase):

    def setUp(self):
        self.db = Database(":memory:")

    def test_execute_and_fetch(self):
        self.db.execute("CREATE TABLE test (id INTEGER PRIMARY KEY, name TEXT)")
        self.db.execute("INSERT INTO test (name) VALUES (?)", ("Test Name",))
        result = self.db.fetch_all("SELECT * FROM test")
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0][1], "Test Name")

    def tearDown(self):
        self.db.close()

if __name__ == '__main__':
    unittest.main()