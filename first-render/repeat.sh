#!/bin/bash
set -euo pipefail
repo=$(git rev-parse --show-toplevel)
old=$(git rev-parse "$1^{commit}")
new=$(git rev-parse "$2^{commit}")
split=${3:-final}
runs=${4:-20}
here=$(cd "$(dirname "$0")" && pwd)
export SPEED_CORPUS=${SPEED_CORPUS:-"$here/corpus"}
export SPEED_LOCK=${SPEED_LOCK:-"$repo/../bench.lock"}
work=$(mktemp -d "$here/results.XXXXXXXX")
cd "$work"
mkdir raw bins
python3 "$here/fetch.py" "$SPEED_CORPUS" "$split"
build() {
    mkdir -p "$1/probe/src" "$1/tree"
    git -C "$repo" archive "$2" | tar -x -C "$1/tree"
    cp "$here/src/main.rs" "$1/probe/src/"
    cp "$here/Cargo.toml" "$here/Cargo.lock" "$1/probe/"
    CARGO_TARGET_DIR="$work/target" cargo build --release --locked --manifest-path "$1/probe/Cargo.toml"
    cp "$work/target/release/first-probe" "bins/$1"
}
build main "$old"
build selected "$new"
for i in 1 2 3; do
    until mkdir "$SPEED_LOCK" 2>/dev/null; do sleep 2; done
    trap 'rmdir "$SPEED_LOCK"' EXIT
    python3 "$here/bench.py" "$split" "s$i" main selected --runs "$runs" --seed "$i"
    rmdir "$SPEED_LOCK"
    trap - EXIT
done
python3 "$here/report.py" main selected raw/s1.csv raw/s2.csv raw/s3.csv
echo "Results in $work/raw"
