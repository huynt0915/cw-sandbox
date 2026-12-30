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
show --once "$fixtures/history.txt" Ann Bob Ann
show --once "$fixtures/history.txt" Ann Bob
show Bob --from "$fixtures/names.txt" --once "$fixtures/history.txt" --loud
show Bob --from "$fixtures/names.txt" --once "$fixtures/history.txt" --loud
line_break_name=$(printf 'Ann\nBob')
show --once "$fixtures/line-break-history.txt" "$line_break_name"
show --once "$fixtures/line-break-history.txt" "$line_break_name"
show --once "$fixtures/concurrent-history.txt" Ann &
show --once "$fixtures/concurrent-history.txt" Ann Bob &
wait
show --once "$fixtures/concurrent-history.txt" Ann Bob
printf '\000"Ann"\n' > "$fixtures/nul-history.txt"
printf '\000"Ann"\nAnn\n' > "$fixtures/nul-names.txt"
show --once "$fixtures/nul-history.txt" --from "$fixtures/nul-names.txt"
show --once "$fixtures/nul-history.txt" --from "$fixtures/nul-names.txt"
mkdir -p "$fixtures/actual/sub" "$fixtures/base"
ln -s "$fixtures/actual/sub" "$fixtures/base/link"
show --once "$fixtures/base/link/../history.txt" Ann
show --once "$fixtures/actual/history.txt" Ann Bob
