from pathlib import Path
import subprocess
import sys
import unittest

import app


class Greeting(unittest.TestCase):
    def test_a_name_is_greeted(self):
        self.assertEqual(app.greet('Ann'), 'Hello, Ann!')

    def test_direct_greetings_preserve_blank_names(self):
        self.assertEqual(app.greet(''), 'Hello, !')
        self.assertEqual(app.greet(' \t'), 'Hello,  \t!')

    def test_command_line_greetings(self):
        cases = [
            ([], 'Hello, world!\n'),
            (['Ann', 'bOB'], 'Hello, Ann!\nHello, bOB!\n'),
            (['--loud', 'Ann'], 'HELLO, ANN!\n'),
            (['--loud', 'Ann', 'Bob'], 'HELLO, ANN!\nHELLO, BOB!\n'),
            (['Ann', '--loud', 'Bob'], 'HELLO, ANN!\nHELLO, BOB!\n'),
            (['Ann', 'Bob', '--loud'], 'HELLO, ANN!\nHELLO, BOB!\n'),
            (['--loud'], 'HELLO, WORLD!\n'),
            (['', 'Ann', ' \t\n', ' bOB ', ''],
             'Hello, Ann!\nHello,  bOB !\n'),
            ([''], 'Hello, world!\n'),
            (['', ' \t\n'], 'Hello, world!\n'),
        ]
        for names, expected in [
            (['', 'Ann', ' \t', ' bOB '], 'HELLO, ANN!\nHELLO,  BOB !\n'),
            (['', ' \t\n'], 'HELLO, WORLD!\n'),
        ]:
            for position in range(len(names) + 1):
                arguments = names[:position] + ['--loud'] + names[position:]
                cases.append((arguments, expected))
        for arguments, expected in cases:
            with self.subTest(arguments=arguments):
                result = subprocess.run(
                    [sys.executable, str(Path(app.__file__).resolve()), *arguments],
                    capture_output=True, text=True, check=True,
                )
                self.assertEqual(result.stdout, expected)
                self.assertEqual(result.stderr, '')


if __name__ == '__main__':
    unittest.main()
