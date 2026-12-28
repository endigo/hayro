"""Time pairs in fresh processes. Reverse their order after each round."""
import argparse
import csv
import os
from pathlib import Path
import random
import subprocess

parser = argparse.ArgumentParser()
parser.add_argument("split", choices=["dev", "held"])
parser.add_argument("tag")
parser.add_argument("base")
parser.add_argument("changed")
parser.add_argument("--runs", type=int, default=10)
parser.add_argument("--seed", type=int, default=1)
args = parser.parse_args()
assert Path(os.environ["SPEED_LOCK"]).is_dir()
files = sorted((Path(os.environ["SPEED_CORPUS"]) / args.split).glob("*.pdf"))
assert len(files) == {"dev": 60, "held": 30}[args.split]

with open(f"raw/{args.tag}.csv", "x") as stream:
    writer = csv.writer(stream)
    writer.writerow("round doc build first second next zoom tiles rss pages count".split())
    for number in range(args.runs):
        random.Random(args.seed * 100 + number).shuffle(files)
        order = [args.base, args.changed]
        if (number + args.seed) % 2 == 0:
            order.reverse()
        for pdf in files:
            for build in order:
                data = subprocess.check_output(
                    ["bins/" + build, "bench", str(pdf)], text=True, timeout=120
                ).strip().split(",")
                assert len(data) == 8
                writer.writerow([number, pdf.name, build, *data])
                stream.flush()
        print(f"{args.tag}  {number + 1}/{args.runs}", flush=True)
