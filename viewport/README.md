# Hayro viewport benchmark

Run from the root of a hayro checkout on macOS with Rust, Python 3.9+, curl and Git.
The script exports each revision to a separate directory, uses its Cargo.lock and
downloads the selected PDFs from public repositories at the versions in ordinary.tsv.
It verifies the size and Git blob ID of every file. No PDFs are bundled.

    bash ../benchmarks/viewport/repeat.sh HEAD^ HEAD held 10

Pass base and changed commit names, then dev or held and the number of rounds per
session. Results remain in a new results directory next to this script. Set
SPEED_CORPUS to an absolute directory containing dev/ and held/ to reuse the
files. The timing lock defaults to bench.lock beside the checkout and can be
overridden with SPEED_LOCK. The script waits for an existing lock to be released.

Each executable invocation handles one file. The first time covers PDF opening
from resident bytes, page lookup, a new cache and rendering. The next two use
that cache for page one and, where present, page two. Full renders have a 1024 px
long edge. The centered window covers 768 × 768 px at 3× and the row-major tiles
cover the whole first page at 1.5× in 512 × 512 px buffers. Timing includes the
final rasterization. The CSV contains nanoseconds and process peak RSS in bytes
on macOS. A zero next-page time indicates a one-page file.

The summary pools the trials for each file before computing medians and quartiles
across files. Percentages use geometric means of paired ratios. The all column
uses the sum of the five times in each trial. Negative changes mean less time or
memory. Run either built binary with pixels and a PDF path to print dimensions
and SHA-256 hashes for all outputs without using those runs for timing.
