#!/bin/bash
# Builds the installer and the portable copy. Usage: build.sh <Windows program> <folder for the results>
set -e
cd "$(dirname "$0")"
EXE=$(realpath "$1"); mkdir -p "$2"; OUT=$(realpath "$2")
makensis -V2 "-DEXE=$EXE" "-DOUT=$OUT/The Long Way Round Setup.exe" game.nsi
W=$(mktemp -d); D="$W/The Long Way Round"; mkdir "$D"
cp "$EXE" "$D/The Long Way Round.exe"
cp -r ../Soundtrack ../Manual.pdf ../*.txt "$D/"
printf '@start "" "%%~dp0The Long Way Round.exe" --safe\r\n' > "$D/Safe mode.cmd"
rm -f "$OUT/The Long Way Round (portable).zip"
python3 -I -c 'import shutil,sys; shutil.make_archive(sys.argv[1], "zip", sys.argv[2], "The Long Way Round")' "$OUT/The Long Way Round (portable)" "$W"
rm -r "$W"; ls -la "$OUT"
