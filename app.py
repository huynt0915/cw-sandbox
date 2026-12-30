"""Greet command-line names and names from an optional text file."""
import fcntl
import json
import io
import os
import stat
import sys
import secrets


# Invalid UTF-8 distinguishes encoded histories from every legacy UTF-8 name.
HISTORY_MAGIC = b'\xffgreeting-history-v1\n'


def first_time_names(filename, names):
    filename = os.path.realpath(filename)
    # Lock the directory inode, which stays stable across history replacements.
    directory = os.open(os.path.dirname(os.path.abspath(filename)), os.O_RDONLY)
    try:
        fcntl.flock(directory, fcntl.LOCK_EX)
        return update_history(directory, os.path.basename(filename), names)
    finally:
        os.close(directory)


def update_history(directory, filename, names):
    try:
        descriptor = os.open(filename, os.O_RDONLY | os.O_NONBLOCK, dir_fd=directory)
        with os.fdopen(descriptor, 'rb') as source:
            if not stat.S_ISREG(os.fstat(source.fileno()).st_mode):
                raise OSError('history must be a regular file')
            content = source.read()
    except FileNotFoundError:
        content = b''
    encoded = content.startswith(HISTORY_MAGIC)
    if encoded:
        content = content[len(HISTORY_MAGIC):]
    # Only CR and LF delimit legacy records; other Unicode separators are names.
    with io.StringIO(content.decode('utf-8'), newline='') as source:
        lines = list(source)
    stored_names = []
    for line in lines:
        name = line.rstrip('\r\n')
        if encoded:
            name = json.loads(name)
            if not isinstance(name, str):
                raise ValueError('invalid history record')
        stored_names.append(name)
    seen = set(stored_names)
    new_names = []
    for name in names:
        if name not in seen:
            seen.add(name)
            new_names.append(name)
    encoded = encoded or any(
        any(character in name for character in '\r\n') or
        any(0xD800 <= ord(character) <= 0xDFFF for character in name)
        for name in new_names
    )
    temporary = None
    try:
        while temporary is None:
            candidate = '.greeting-' + secrets.token_hex(16)
            try:
                descriptor = os.open(
                    candidate, os.O_WRONLY | os.O_CREAT | os.O_EXCL,
                    0o600, dir_fd=directory,
                )
            except FileExistsError:
                continue
            temporary = candidate
        with os.fdopen(descriptor, 'w', encoding='utf-8', newline='') as target:
            if encoded:
                target.buffer.write(HISTORY_MAGIC)
                for name in stored_names + new_names:
                    target.write(json.dumps(name, ensure_ascii=True) + '\n')
            else:
                target.writelines(lines)
                if lines and not lines[-1].endswith(('\r', '\n')):
                    target.write('\n')
                for name in new_names:
                    target.write(name + '\n')
            target.flush()
            os.fsync(target.fileno())
        os.replace(temporary, filename, src_dir_fd=directory, dst_dir_fd=directory)
        temporary = None
    finally:
        if temporary is not None:
            os.unlink(temporary, dir_fd=directory)
    return new_names


def greet(name):
    return 'Hello, %s!' % name


def main(arguments):
    loud = False
    names = []
    filename = None
    history = None
    arguments = iter(arguments)
    for argument in arguments:
        if argument == '--loud':
            loud = True
        elif argument in ('--from', '--once'):
            value = next(arguments, None)
            if value is None or value in ('--loud', '--from', '--once'):
                print('%s requires a filename' % argument, file=sys.stderr)
                return 2
            if argument == '--from':
                filename = value
            else:
                history = value
        elif argument.strip():
            names.append(argument)
    if filename is not None:
        try:
            with open(filename, encoding='utf-8') as source:
                file_names = []
                for index, line in enumerate(source):
                    if index == 0:
                        line = line.removeprefix('\ufeff')
                    file_names.append(line.rstrip('\r\n'))
        except (OSError, UnicodeError, ValueError) as error:
            print('Cannot read %s: %s' % (filename, error), file=sys.stderr)
            return 2
        names.extend(name for name in file_names if name.strip())
    if history is not None:
        try:
            names = first_time_names(history, names)
        except (OSError, UnicodeError, ValueError) as error:
            print('Cannot update history %s: %s' % (history, error), file=sys.stderr)
            return 2
        if not names:
            return 0
    if len(names) > 1:
        names = [', '.join(names[:-1]) + ' and ' + names[-1]]
    for name in names or ['world']:
        greeting = greet(name)
        print(greeting.upper() if loud else greeting)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
