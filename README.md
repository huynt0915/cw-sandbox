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

Use `--once FILE` to keep persistent UTF-8 greeting history. Only supplied
names absent from that history are greeted. Duplicates are included once,
in first occurrence order, with command-line names before `--from` names.
Matching is exact: casing and meaningful spacing are preserved. `--loud`
uppercases the greeting but leaves recorded names unchanged.

    python3 app.py --once history.txt Ann Bob Ann
    python3 app.py --once history.txt Ann Bob
    python3 app.py Bob --from names.txt --once history.txt --loud

The first command creates a missing history file and records Ann and Bob
on separate lines. The second prints nothing and exits successfully.
With `--once`, empty or already greeted input also prints nothing, with
exit code 0. Existing history is retained when new names are added.
History read, creation, or update failures produce a diagnostic on standard
error and exit code 2, with no greeting. Updates are written to a temporary
file beside the history and then replaced, preserving prior history if a
write fails; the history directory must allow creating and replacing files.

Concurrent runs serialize the complete history update using a POSIX advisory
lock on the resolved containing directory, so successful updates retain all names and
only one run greets a shared name. This requires POSIX `fcntl` file locking;
histories in the same directory share a lock. History must be a regular file.
Paths containing symlinks and `..` resolve before locking. History reads,
temporary files, replacement, and cleanup stay anchored to that locked directory,
even if its pathname is renamed or replaced during a run.
Ordinary histories remain plain UTF-8 lines, including literal NUL-prefixed
names from `--from`. When a name contains a carriage return, newline, or a
surrogate character, the history migrates to JSON strings, one per line,
following a binary format marker (byte FF and `greeting-history-v1` plus LF).
The marker cannot collide with valid UTF-8 legacy history. Existing names
retain their exact meaning through migration and subsequent runs.

    name=$(printf 'Ann\nBob')
    python3 app.py --once history.txt "$name"
    python3 app.py --once history.txt "$name"
