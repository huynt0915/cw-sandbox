from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock
import contextlib
import io

import app


class Greeting(unittest.TestCase):
    def run_cli(self, arguments):
        return subprocess.run(
            [sys.executable, str(Path(app.__file__).resolve()), *arguments],
            capture_output=True, text=True,
        )

    def test_once_line_break_names(self):
        with tempfile.TemporaryDirectory() as directory:
            history = Path(directory) / 'history'
            history.write_bytes(b'Old\r\nLegacy')
            names = ['Ann\nBob', 'Ann\r', 'Cy\n', 'Dee\r\nEve',
                     '\nFrank', 'Grace\rHank', '"quoted"', r'back\slash']
            result = self.run_cli(['--once', str(history), *names])
            self.assertEqual((result.returncode, result.stderr), (0, ''))
            result = self.run_cli(['--once', str(history), *names, 'Old', 'Legacy'])
            self.assertEqual((result.returncode, result.stdout, result.stderr), (0, '', ''))
            result = self.run_cli(['--once', str(history), 'Ann', 'Bob', 'Cy'])
            self.assertEqual((result.returncode, result.stdout, result.stderr),
                             (0, 'Hello, Ann, Bob and Cy!\n', ''))
            result = self.run_cli(['--once', str(history), *names, 'Ann', 'Bob', 'Cy'])
            self.assertEqual((result.returncode, result.stdout, result.stderr), (0, '', ''))

    def test_once_literal_nul_history_and_migration(self):
        with tempfile.TemporaryDirectory() as directory:
            history = Path(directory) / 'history'
            source = Path(directory) / 'names'
            literal = '\0"Ann"'
            history.write_text(literal + '\n')
            source.write_text(literal + '\n\0not-json\n')
            arguments = ['--once', str(history), '--from', str(source)]
            result = self.run_cli(arguments)
            self.assertEqual((result.returncode, result.stdout, result.stderr),
                             (0, 'Hello, \0not-json!\n', ''))
            result = self.run_cli(arguments)
            self.assertEqual((result.returncode, result.stdout, result.stderr), (0, '', ''))
            result = self.run_cli(['--once', str(history), 'Ann', 'line\nbreak'])
            self.assertEqual((result.returncode, result.stdout, result.stderr),
                             (0, 'Hello, Ann and line\nbreak!\n', ''))
            result = self.run_cli(arguments + ['Ann', 'line\nbreak'])
            self.assertEqual((result.returncode, result.stdout, result.stderr), (0, '', ''))

    def test_once_concurrent_updates(self):
        # Pause the first process immediately before replacement. The second
        # must wait, then read the committed history rather than a stale copy.
        script = """
import app
import sys
original = app.os.replace
def replace(source, target, **kwargs):
    print('ready', flush=True)
    sys.stdin.readline()
    original(source, target, **kwargs)
app.os.replace = replace
sys.exit(app.main(sys.argv[1:]))
"""
        for second_name, alias_first in (('Bob', False), ('Ann', False),
                                         ('Bob', True), ('Ann', True)):
            with self.subTest(second_name=second_name), tempfile.TemporaryDirectory() as directory:
                actual = Path(directory) / 'actual'
                (actual / 'sub').mkdir(parents=True)
                base = Path(directory) / 'base'
                base.mkdir()
                (base / 'link').symlink_to(actual / 'sub', target_is_directory=True)
                history = actual / 'history'
                alias = base / 'link' / '..' / 'history'
                first_path, second_path = ((alias, history) if alias_first
                                           else (history, alias))
                history.write_text('Old\n')
                first = subprocess.Popen(
                    [sys.executable, '-c', script, '--once', str(first_path), 'Ann'],
                    stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE, text=True,
                )
                second = None
                try:
                    self.assertEqual(first.stdout.readline(), 'ready\n')
                    second = subprocess.Popen(
                        [sys.executable, str(Path(app.__file__).resolve()),
                         '--once', str(second_path), second_name],
                        stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                    )
                    with self.assertRaises(subprocess.TimeoutExpired):
                        second.communicate(timeout=0.2)
                    output, errors = first.communicate(input='\n', timeout=5)
                    self.assertEqual((first.returncode, output, errors),
                                     (0, 'Hello, Ann!\n', ''))
                    output, errors = second.communicate(timeout=5)
                    expected = 'Hello, Bob!\n' if second_name == 'Bob' else ''
                    self.assertEqual((second.returncode, output, errors), (0, expected, ''))
                    expected_history = 'Old\nAnn\n' + ('Bob\n' if second_name == 'Bob' else '')
                    self.assertEqual(history.read_text(), expected_history)
                finally:
                    for process in (first, second):
                        if process is not None:
                            if process.poll() is None:
                                process.kill()
                            process.communicate()

    def test_once_directory_replaced_after_lock(self):
        for fail_write in (False, True):
            with self.subTest(fail_write=fail_write), tempfile.TemporaryDirectory() as root:
                directory = Path(root) / 'original'
                directory.mkdir()
                moved = Path(root) / 'moved'
                replacement = Path(root) / 'replacement'
                history = directory / 'history'
                history.write_text('Old\n')
                original_flock = app.fcntl.flock

                def replace_directory(descriptor, operation):
                    original_flock(descriptor, operation)
                    directory.rename(moved)
                    replacement.mkdir()
                    (replacement / 'history').write_text('Old\n')
                    directory.symlink_to(replacement, target_is_directory=True)
                    # A second run uses the replacement directory's lock.
                    result = self.run_cli(['--once', str(history), 'Bob'])
                    self.assertEqual((result.returncode, result.stdout, result.stderr),
                                     (0, 'Hello, Bob!\n', ''))

                output, errors = io.StringIO(), io.StringIO()
                with contextlib.ExitStack() as stack:
                    stack.enter_context(mock.patch('app.fcntl.flock', side_effect=replace_directory))
                    if fail_write:
                        stack.enter_context(mock.patch('app.os.fsync', side_effect=OSError('disk full')))
                    stack.enter_context(contextlib.redirect_stdout(output))
                    stack.enter_context(contextlib.redirect_stderr(errors))
                    status = app.main(['--once', str(history), 'Ann'])
                self.assertEqual((status, output.getvalue()),
                                 (2, '') if fail_write else (0, 'Hello, Ann!\n'))
                self.assertEqual(bool(errors.getvalue()), fail_write)
                self.assertEqual((moved / 'history').read_text(),
                                 'Old\n' if fail_write else 'Old\nAnn\n')
                self.assertEqual((replacement / 'history').read_text(), 'Old\nBob\n')
                self.assertEqual(list(moved.iterdir()), [moved / 'history'])
                self.assertEqual(list(replacement.iterdir()), [replacement / 'history'])

    def test_once_fifo_fails_without_waiting(self):
        with tempfile.TemporaryDirectory() as directory:
            history = Path(directory) / 'history'
            app.os.mkfifo(history)
            result = subprocess.run(
                [sys.executable, str(Path(app.__file__).resolve()),
                 '--once', str(history), 'Ann'],
                capture_output=True, text=True, timeout=5,
            )
            self.assertEqual((result.returncode, result.stdout), (2, ''))
            self.assertIn('regular file', result.stderr)

    def test_once_creation_and_repeat(self):
        with tempfile.TemporaryDirectory() as directory:
            history = Path(directory) / 'history'
            arguments = ['--once', str(history), 'Ann', 'Bob', 'Ann', 'Cy']
            result = self.run_cli(arguments)
            self.assertEqual((result.returncode, result.stdout, result.stderr),
                             (0, 'Hello, Ann, Bob and Cy!\n', ''))
            self.assertEqual(history.read_text(), 'Ann\nBob\nCy\n')
            result = self.run_cli(arguments)
            self.assertEqual((result.returncode, result.stdout, result.stderr), (0, '', ''))
            result = self.run_cli(['--once', str(history), 'Dee'])
            self.assertEqual(result.stdout, 'Hello, Dee!\n')
            self.assertEqual(history.read_text(), 'Ann\nBob\nCy\nDee\n')

    def test_once_sources_casing_and_spacing(self):
        with tempfile.TemporaryDirectory() as directory:
            history = Path(directory) / 'history'
            source = Path(directory) / 'names'
            history.write_bytes(b'Ann\r\nOld')
            source.write_bytes(b'Bob\r\nAnn\r\n ann \r\nCy\r\n')
            arguments = ['--from', str(source), 'Bob', 'ann', 'Bob',
                         '--once', str(history), '--loud']
            result = self.run_cli(arguments)
            self.assertEqual((result.returncode, result.stdout, result.stderr),
                             (0, 'HELLO, BOB, ANN,  ANN  AND CY!\n', ''))
            self.assertEqual(history.read_bytes(), b'Ann\r\nOld\nBob\nann\n ann \nCy\n')
            self.assertEqual(self.run_cli(arguments).stdout, '')

    def test_once_empty_creates_history_without_greeting(self):
        with tempfile.TemporaryDirectory() as directory:
            history = Path(directory) / 'history'
            result = self.run_cli(['--once', str(history), '', '  ', '--loud'])
            self.assertEqual((result.returncode, result.stdout, result.stderr), (0, '', ''))
            self.assertEqual(history.read_bytes(), b'')

    def test_once_access_errors(self):
        with tempfile.TemporaryDirectory() as directory:
            invalid = Path(directory) / 'invalid'
            invalid.write_bytes(b'Ann\n\xff')
            for arguments in (['Ann', '--once'], ['Ann', '--once', '--loud'],
                              ['Ann', '--once', '--from'],
                              ['Ann', '--once', directory],
                              ['Ann', '--once', str(invalid)],
                              ['Ann', '--once', str(Path(directory) / 'absent' / 'history')]):
                with self.subTest(arguments=arguments):
                    result = self.run_cli(arguments)
                    self.assertEqual((result.returncode, result.stdout), (2, ''))
                    self.assertTrue(result.stderr)
            self.assertEqual(invalid.read_bytes(), b'Ann\n\xff')

    def test_once_failed_updates_preserve_history(self):
        with tempfile.TemporaryDirectory() as directory:
            history = Path(directory) / 'history'
            original = b'Ann\r\nOld'
            history.write_bytes(original)
            original_open = app.os.open

            def fail_creation(path, flags, *args, **kwargs):
                if flags & app.os.O_CREAT:
                    raise OSError('write failed')
                return original_open(path, flags, *args, **kwargs)

            for operation in ('os.open', 'os.fsync', 'os.replace'):
                with self.subTest(operation=operation):
                    output, errors = io.StringIO(), io.StringIO()
                    failure = fail_creation if operation == 'os.open' else OSError('write failed')
                    with mock.patch('app.' + operation, side_effect=failure):
                        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(errors):
                            status = app.main(['Ann', 'Bob', '--once', str(history)])
                    self.assertEqual((status, output.getvalue()), (2, ''))
                    self.assertTrue(errors.getvalue())
                    self.assertEqual(history.read_bytes(), original)
                    self.assertEqual(list(Path(directory).iterdir()), [history])

    def test_once_partial_write_preserves_history(self):
        with tempfile.TemporaryDirectory() as directory:
            history = Path(directory) / 'history'
            history.write_bytes(b'Ann\n')
            original_fdopen = app.os.fdopen

            @contextlib.contextmanager
            def partial_write(descriptor, mode, **kwargs):
                with original_fdopen(descriptor, mode, **kwargs) as target:
                    if mode == 'w':
                        target.write('partial write')
                        target.flush()
                        proxy = mock.Mock(wraps=target)
                        proxy.write.side_effect = OSError('disk full')
                        yield proxy
                    else:
                        yield target

            output, errors = io.StringIO(), io.StringIO()
            with mock.patch('app.os.fdopen', side_effect=partial_write):
                with contextlib.redirect_stdout(output), contextlib.redirect_stderr(errors):
                    status = app.main(['Bob', '--once', str(history)])
            self.assertEqual((status, output.getvalue()), (2, ''))
            self.assertIn('disk full', errors.getvalue())
            self.assertEqual(history.read_bytes(), b'Ann\n')
            self.assertEqual(list(Path(directory).iterdir()), [history])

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
