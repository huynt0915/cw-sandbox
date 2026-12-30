# cw-sandbox

A small program for trying out an automated issue-to-release workflow. Nothing here is meant to be used.

    python3 app.py hello
    python3 -m unittest

Multiple names produce one greeting in the supplied order and casing:
`python3 app.py Ann Bob` prints `Hello, Ann and Bob!`, and
`python3 app.py Ann Bob Cam` prints `Hello, Ann, Bob and Cam!`.
Earlier names are separated by commas, with “and” before the final name.

Add `--loud` before, between, or after names to uppercase the complete greeting.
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
