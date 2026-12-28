import sys
import csv
import hashlib
import json
import subprocess
from pathlib import Path
from urllib.parse import quote


def download(url):
    return subprocess.check_output([
        "curl", "--fail", "--silent", "--show-error", "--location",
        "--retry", "3", "--max-time", "90", url,
    ])


def fetch(root, split, rows):
    folder = root / split
    folder.mkdir(parents=True, exist_ok=True)
    trees = {}
    for row in rows:
        if row["split"] != split:
            continue
        dest = folder / (row["name"] + ".pdf")
        repo, revision, blob = row["repo"], row["revision"], row["blob"]
        if dest.exists():
            data = dest.read_bytes()
        else:
            if (repo, revision) not in trees:
                url = f"https://api.github.com/repos/{repo}/git/trees/{revision}?recursive=1"
                tree = json.loads(download(url))
                trees[repo, revision] = {item["sha"]: item["path"] for item in tree["tree"]}
            path = quote(trees[repo, revision][blob])
            data = download(f"https://raw.githubusercontent.com/{repo}/{revision}/{path}")
        header = f"blob {len(data)}\0".encode()
        if (len(data) != int(row["bytes"]) or b"%PDF-" not in data[:1024]
                or hashlib.sha1(header + data).hexdigest() != blob):
            raise ValueError(f"file does not match manifest: {dest}")
        if not dest.exists():
            dest.write_bytes(data)
        print(dest, flush=True)



def main():
    here = Path(__file__).parent
    root = Path(sys.argv[1])
    split = sys.argv[2]
    if split in ("dev", "held", "final"):
        part = "dev" if split == "dev" else "held"
        with (here / "ordinary.tsv").open() as f:
            fetch(root, part, csv.DictReader(f, delimiter="\t"))
    if split in ("fresh", "final"):
        folder = root / "fresh"
        folder.mkdir(parents=True, exist_ok=True)
        with (here / "fresh.tsv").open() as f:
            for row in csv.DictReader(f, delimiter="\t"):
                dest = folder / row["file"]
                data = dest.read_bytes() if dest.exists() else download(row["url"])
                if hashlib.sha256(data).hexdigest() != row["sha256"]:
                    raise ValueError(f"file does not match manifest: {dest}")
                if not dest.exists():
                    dest.write_bytes(data)
                print(dest, flush=True)


if __name__ == "__main__":
    main()
