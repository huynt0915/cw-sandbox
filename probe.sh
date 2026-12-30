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
fixtures=$(mktemp -d) || exit 1
trap 'rm -rf "$fixtures"' EXIT HUP INT TERM
printf 'Cy\r\n\r\n \t\r\n Dee \r\n' > "$fixtures/names.txt"
printf '\n \t\n' > "$fixtures/blank.txt"
printf '\357\273\277Ann\n\n Bob \n' > "$fixtures/bom-names.txt"
printf '\357\273\277' > "$fixtures/bom-only.txt"
show --from "$fixtures/bom-names.txt"
show Cy --from "$fixtures/bom-names.txt" --loud
show --from "$fixtures/bom-only.txt"
show Ann --from "$fixtures/bom-only.txt"
show --from "$fixtures/names.txt"
show --from "$fixtures/names.txt" --loud
show Ann --from "$fixtures/names.txt" Bob
show --loud --from "$fixtures/names.txt"
show --from "$fixtures/names.txt" Ann --loud Bob
show --from "$fixtures/blank.txt"
show Ann --from "$fixtures/missing.txt"
show Ann --from
