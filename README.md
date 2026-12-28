# Benchmarks for four hayro pull requests

Check out this branch as `benchmarks` next to a hayro clone. The PDFs are not included, the scripts download them from public sources and check their hashes.

- `viewport/`: first render, next page, zoomed window and tiles, with peak RSS
- `first-render/`: opening a PDF and rendering page one in a fresh process
- `size.sh`: raw, gzip and Brotli size of a stripped library that renders a page, before and after a commit
- `second-check/`: a separately written program, and its results on the 90 PDFs of `viewport/ordinary.tsv` (Apple M5 Pro, 9 rounds). `results.json` holds the median milliseconds for first render, repeat render, zoomed window and tiles. `main+` is `main` measured a second time, to show the noise
