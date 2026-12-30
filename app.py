"""Says words, one line for each command line argument: python3 app.py hello"""
import sys


def greet(name):
    return 'Hello, %s!' % name


if __name__ == '__main__':
    loud = '--loud' in sys.argv[1:]
    names = [name for name in sys.argv[1:] if name != '--loud' and name.strip()]
    for name in names or ['world']:
        greeting = greet(name)
        print(greeting.upper() if loud else greeting)
