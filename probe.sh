#!/bin/sh
# Shows what the installed copy in $SITE does. Run after every release; its output is what the release is judged by.
echo "running commit: $(cat "$SITE/COMMIT")"
show() { echo "\$ python3 app.py $*"; python3 -B "$SITE/app.py" "$@"; echo "exit $?"; }
show
show Ann Bob
show Ann Bob Cam
show --loud Ann
show Ann --loud Bob
show Ann Bob --loud
show --loud
show '' Ann '   ' Bob
show '' '   '
