"""Says words, one line for each command line argument: python3 app.py hello"""
import sys


def greet(name):
    return 'Hello, %s!' % name


if __name__ == '__main__':
    for name in sys.argv[1:] or ['world']:
        print(greet(name))
