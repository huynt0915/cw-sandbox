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

Use `--from FILE` to read UTF-8 names, one per line. Multiple names share
one group greeting whether supplied as arguments, from a file, or both.
A file containing Ann and Bob on separate lines produces `Hello, Ann and Bob!`;
adding Cam as a third line produces `Hello, Ann, Bob and Cam!`. Command-line names
come first, followed by file names in file order, wherever `--from FILE`
appears. `--loud` applies to both sources wherever the flag appears.
An optional UTF-8 BOM at the start of a file is ignored. A BOM-only file
counts as empty: command-line names are still greeted, or the world if none
remain. U+FEFF characters elsewhere and in command-line names are preserved.
Unix and Windows line endings are removed; other spacing is preserved.
Blank names are skipped, and if both sources are empty or blank, the
program greets the world.

    python3 app.py --from names.txt
    python3 app.py Ann --from names.txt Bob --loud

An unreadable file or a missing filename after `--from` produces a
diagnostic on standard error and exit code 2, with no greetings, even
when command-line names were supplied.
