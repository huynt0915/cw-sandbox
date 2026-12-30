"""Greets the supplied names in one line: python3 app.py Ann Bob"""
import sys


def greet(name):
    return 'Hello, %s!' % name


if __name__ == '__main__':
    loud = '--loud' in sys.argv[1:]
    names = [name for name in sys.argv[1:] if name != '--loud' and name.strip()]
    if len(names) > 1:
        name = ', '.join(names[:-1]) + ' and ' + names[-1]
    else:
        name = (names or ['world'])[0]
    greeting = greet(name)
    print(greeting.upper() if loud else greeting)
