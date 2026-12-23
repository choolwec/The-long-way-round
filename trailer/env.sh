# Folders for filming; run from the top of the repository: . trailer/env.sh
R=$(pwd -W 2>/dev/null || pwd)
export LWR_HOME="$R/trailer/work/home" FILM="$R/trailer/work/shots" TEMP="$R/trailer/work" TMP="$R/trailer/work" TMPDIR="$R/trailer/work"
export FFMPEG="${FFMPEG:-ffmpeg}"
mkdir -p "$LWR_HOME" "$FILM"
film() { ( cd "$R" && ./target/release/examples/film "$@" ); }
