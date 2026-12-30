from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import app


class Greeting(unittest.TestCase):
    def run_cli(self, arguments):
        return subprocess.run(
            [sys.executable, str(Path(app.__file__).resolve()), *arguments],
            capture_output=True, text=True,
        )

    def test_file_greetings(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / 'names.txt'
            for contents in (b'\xef\xbb\xbfAnn\n\n \t\n bOB \nCy',
                             b'\xef\xbb\xbfAnn\r\n\r\n \t\r\n bOB \r\nCy',
                             b'Ann\n\n \t\n bOB \nCy',
                             b'Ann\r\n\r\n \t\r\n bOB \r\nCy'):
                source.write_bytes(contents)
                for position in range(3):
                    arguments = ['Dee', 'Eve']
                    arguments[position:position] = ['--from', str(source)]
                    expected = 'Hello, Dee, Eve, Ann,  bOB  and Cy!\n'
                    result = self.run_cli(arguments)
                    self.assertEqual((result.returncode, result.stdout, result.stderr),
                                     (0, expected, ''))
                    for loud_position in range(len(arguments) + 1):
                        if arguments[loud_position - 1:loud_position] == ['--from']:
                            continue
                        loud_arguments = arguments[:loud_position] + ['--loud'] + arguments[loud_position:]
                        result = self.run_cli(loud_arguments)
                        self.assertEqual((result.returncode, result.stdout, result.stderr),
                                         (0, expected.upper(), ''))
                result = self.run_cli(['--from', str(source)])
                self.assertEqual(result.stdout, 'Hello, Ann,  bOB  and Cy!\n')
                self.assertEqual((result.returncode, result.stderr), (0, ''))

    def test_small_file_groups(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / 'names.txt'
            for contents, names, expected in (
                ('\ufeffAnn', [], 'Hello, Ann!\n'),
                ('\ufeffAnn\n\nBob\n', [], 'Hello, Ann and Bob!\n'),
                ('Ann\n\nBob\n', [], 'Hello, Ann and Bob!\n'),
                ('Bob\n', ['Ann'], 'Hello, Ann and Bob!\n'),
                (' bOB \n\t\n', [], 'Hello,  bOB !\n'),
            ):
                source.write_text(contents, encoding='utf-8')
                arguments = [*names, '--from', str(source)]
                for position in range(len(arguments) + 1):
                    if arguments[position - 1:position] == ['--from']:
                        continue
                    for flags in ([], ['--loud']):
                        with self.subTest(contents=contents, names=names,
                                          position=position, flags=flags):
                            result = self.run_cli(arguments[:position] + flags
                                                  + arguments[position:])
                            self.assertEqual(
                                (result.returncode, result.stdout, result.stderr),
                                (0, expected.upper() if flags else expected, ''),
                            )

    def test_empty_file_names(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / 'names.txt'
            for contents in ('', '\n \t\n', '\ufeff', '\ufeff\n \t\n'):
                source.write_text(contents, encoding='utf-8')
                for names, expected in (([], 'Hello, world!\n'),
                                        (['', ' \t'], 'Hello, world!\n'),
                                        (['Ann'], 'Hello, Ann!\n')):
                    for flags in ([], ['--loud']):
                        result = self.run_cli([*names, '--from', str(source), *flags])
                        self.assertEqual((result.returncode, result.stdout, result.stderr),
                                         (0, expected.upper() if flags else expected, ''))

    def test_noninitial_bom_is_preserved(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / 'names.txt'
            source.write_text('\ufeff\ufeffAnn\nB\ufeffob\n\ufeffCy', encoding='utf-8')
            result = self.run_cli(['\ufeffDee', '--from', str(source)])
            self.assertEqual(
                (result.returncode, result.stdout, result.stderr),
                (0, 'Hello, \ufeffDee, \ufeffAnn, B\ufeffob and \ufeffCy!\n', ''),
            )

    @unittest.skipUnless(Path('/dev/stdin').exists(), '/dev/stdin is unavailable')
    def test_nonseekable_file(self):
        for contents, expected in (
            ('Ann\n', 'Hello, Ann!\n'),
            ('', 'Hello, world!\n'),
            ('\ufeffAnn\n', 'Hello, Ann!\n'),
            ('\ufeff', 'Hello, world!\n'),
        ):
            with self.subTest(contents=contents):
                result = subprocess.run(
                    [sys.executable, str(Path(app.__file__).resolve()),
                     '--from', '/dev/stdin'],
                    input=contents, capture_output=True, text=True, encoding='utf-8',
                )
                self.assertEqual((result.returncode, result.stdout, result.stderr),
                                 (0, expected, ''))

    def test_truncated_bom_is_invalid_utf8(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / 'names.txt'
            for contents in (b'\xef', b'\xef\xbb'):
                source.write_bytes(contents)
                for names in ([], ['Ann']):
                    with self.subTest(contents=contents, names=names):
                        result = self.run_cli([*names, '--from', str(source)])
                        self.assertEqual(result.returncode, 2)
                        self.assertEqual(result.stdout, '')
                        self.assertIn('Cannot read %s:' % source, result.stderr)

    def test_file_errors_print_no_greetings(self):
        with tempfile.TemporaryDirectory() as directory:
            invalid = Path(directory) / 'invalid.txt'
            invalid.write_bytes(b'Ann\n\xff')
            for arguments in (['--from'], ['Ann', '--from'],
                              ['Ann', '--from', '--loud'],
                              ['--from', str(Path(directory) / 'missing.txt')],
                              ['Ann', '--from', directory],
                              ['Ann', '--from', str(invalid)]):
                with self.subTest(arguments=arguments):
                    result = self.run_cli(arguments)
                    self.assertEqual(result.returncode, 2)
                    self.assertEqual(result.stdout, '')
                    self.assertTrue(result.stderr)

    def test_a_name_is_greeted(self):
        self.assertEqual(app.greet('Ann'), 'Hello, Ann!')

    def test_direct_greetings_preserve_blank_names(self):
        self.assertEqual(app.greet(''), 'Hello, !')
        self.assertEqual(app.greet(' \t'), 'Hello,  \t!')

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
