# First-render benchmark

With the PR checked out in a hayro clone, check out this branch as `benchmarks` beside the clone. From the repository root, run

```sh
bash ../benchmarks/first-render/repeat.sh 670292085ab2c33b8e568b285e3cdc9f87a54e25 HEAD final 20
```

Requires Bash, Git, tar, curl, Python 3.9+ and a Rust toolchain. Measured with Rust 1.100.1 on Apple silicon. The script downloads the public inputs into its own corpus directory and checks the original 30 Git blobs and 36 additional SHA-256 hashes. Set SPEED_CORPUS to an absolute cache directory to reuse held/ and fresh/ with precisely these files. It takes a directory lock at ../bench.lock relative to the clone during each timing session. SPEED_LOCK can override that path. Leave enough space for two source exports and the release build.

The script builds both git revisions against the same Cargo.lock, with default hayro features and release line tables. It runs three sessions, each with 20 trials per file per build. The last two arguments select the PDF partition (dev, held, fresh or final for held plus fresh) and trials per session. Each process reads one PDF before the clock starts, then opens it, constructs a document cache, accesses page one and renders at 1024 pixels on the long edge. It measures through the return of the pixmap. Input and output are live at peak RSS sampling. The result directory retains the raw CSVs. RSS is reported in MiB using macOS getrusage byte units.

For each PDF, take each build's median over all trials. The headline percentage is the geometric mean of the paired ratios minus one, expressed as a percent. Negative changes mean lower time or RSS. The displayed times are the median and quartiles across files in milliseconds. Session intervals resample complete paired rounds 2,000 times and give the 2.5th and 97.5th percentiles. These intervals describe timing noise for this particular set of files.
