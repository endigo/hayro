#!/bin/bash
set -euo pipefail
repo=$(git rev-parse --show-toplevel)
base=$(git rev-parse "$1^{commit}")
changed=$(git rev-parse "$2^{commit}")
split=${3:-held}
runs=${4:-10}
here=$(cd "$(dirname "$0")" && pwd)
export SPEED_CORPUS=${SPEED_CORPUS:-"$here/corpus"}
export SPEED_LOCK=${SPEED_LOCK:-"$repo/../bench.lock"}
work=$(mktemp -d "$here/results.XXXXXXXX")
cd "$work"
mkdir raw bins
python3 "$here/fetch_corpus.py" "$SPEED_CORPUS" "$split"
build() {
    mkdir -p "$1/probe/src" "$1/tree"
    git -C "$repo" archive "$2" | tar -x -C "$1/tree"
    cp "$here/src/main.rs" "$1/probe/src"
    cp "$here/Cargo.toml" "$1/probe"
    cp "$1/tree/Cargo.lock" "$1/probe"
    cargo build --release --manifest-path "$1/probe/Cargo.toml"
    cp "$1/probe/target/release/speed-probe" "bins/$1"
}
build base "$base"
build changed "$changed"
for i in 1 2 3; do
    until mkdir "$SPEED_LOCK" 2>/dev/null; do sleep 3; done
    trap 'rmdir "$SPEED_LOCK"' EXIT
    python3 "$here/bench.py" "$split" "s$i" base changed --runs "$runs" --seed "$i"
    rmdir "$SPEED_LOCK"
    trap - EXIT
done
python3 "$here/report.py" base changed raw/s1.csv raw/s2.csv raw/s3.csv
echo "CSV directory $work/raw"
