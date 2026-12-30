import unittest

import app


class Greeting(unittest.TestCase):
    def test_a_name_is_greeted(self):
        self.assertEqual(app.greet('Ann'), 'Hello, Ann!')


if __name__ == '__main__':
    unittest.main()
