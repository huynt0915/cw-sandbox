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

Empty and whitespace-only command-line names are skipped. Remaining names
are greeted in their original order, with their spacing unchanged. If all
names are blank, the program greets the world, just as when no names are
supplied. `--loud` applies to these greetings wherever the flag appears.

    python3 app.py '' Ann '   ' Bob
    python3 app.py '' '   '
