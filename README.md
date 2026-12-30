# cw-sandbox

A small program for trying out an automated issue-to-release workflow. Nothing here is meant to be used.

    python3 app.py hello
    python3 -m unittest

Add `--loud` before, between, or after names to uppercase every greeting.
With no names, it prints `HELLO, WORLD!`. Without the flag, greetings keep
their existing casing and default to `Hello, world!`.

    python3 app.py --loud Ann
    python3 app.py Ann --loud Bob
    python3 app.py Ann Bob --loud
    python3 app.py --loud
