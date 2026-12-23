import unittest
from calc import add

class TestCalc(unittest.TestCase):
    def test_add_2_3(self):
        self.assertEqual(add(2, 3), 5)
        self.assertEqual(add(4, 5), 9)

if __name__ == '__main__':
    unittest.main()