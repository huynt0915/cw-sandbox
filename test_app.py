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

    def test_group_greetings_are_documented_and_probed(self):
        project = Path(app.__file__).resolve().parent
        readme = (project / 'README.md').read_text(encoding='utf-8')
        self.assertIn('`python3 app.py Ann Bob` prints `Hello, Ann and Bob!`', readme)
        self.assertIn(
            '`python3 app.py Ann Bob Cam` prints `Hello, Ann, Bob and Cam!`',
            readme,
        )
        probe_lines = (project / 'probe.sh').read_text(encoding='utf-8').splitlines()
        self.assertIn('show Ann Bob Cam', probe_lines)

    def test_command_line_greetings(self):
        cases = [
            ([], 'Hello, world!\n'),
            (['Ann'], 'Hello, Ann!\n'),
            (['Ann', 'Bob'], 'Hello, Ann and Bob!\n'),
            (['Ann', 'bOB'], 'Hello, Ann and bOB!\n'),
            (['Ann', 'Bob', 'Cam'], 'Hello, Ann, Bob and Cam!\n'),
            (['Cam', 'aNN', 'bOB', 'Dee'], 'Hello, Cam, aNN, bOB and Dee!\n'),
            (['--loud', 'Ann'], 'HELLO, ANN!\n'),
            (['Ann', '--loud'], 'HELLO, ANN!\n'),
            (['--loud', 'Ann', 'Bob'], 'HELLO, ANN AND BOB!\n'),
            (['Ann', '--loud', 'Bob'], 'HELLO, ANN AND BOB!\n'),
            (['Ann', 'Bob', '--loud'], 'HELLO, ANN AND BOB!\n'),
            (['--loud', 'Ann', 'bOB', 'Cam'], 'HELLO, ANN, BOB AND CAM!\n'),
            (['Ann', '--loud', 'bOB', 'Cam'], 'HELLO, ANN, BOB AND CAM!\n'),
            (['Ann', 'bOB', 'Cam', '--loud'], 'HELLO, ANN, BOB AND CAM!\n'),
            (['--loud'], 'HELLO, WORLD!\n'),
            (['', 'Ann', ' \t\n', ' bOB ', ''],
             'Hello, Ann and  bOB !\n'),
            ([''], 'Hello, world!\n'),
            (['', ' \t\n'], 'Hello, world!\n'),
        ]
        for names, expected in [
            (['', 'Ann', ' \t', ' bOB '], 'HELLO, ANN AND  BOB !\n'),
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
