"""Greet command-line names and names from an optional text file."""
import sys


def greet(name):
    return 'Hello, %s!' % name


def main(arguments):
    loud = False
    names = []
    filename = None
    arguments = iter(arguments)
    for argument in arguments:
        if argument == '--loud':
            loud = True
        elif argument == '--from':
            filename = next(arguments, None)
            if filename is None or filename in ('--loud', '--from'):
                print('--from requires a filename', file=sys.stderr)
                return 2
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
    if len(names) > 1:
        names = [', '.join(names[:-1]) + ' and ' + names[-1]]
    for name in names or ['world']:
        greeting = greet(name)
        print(greeting.upper() if loud else greeting)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
