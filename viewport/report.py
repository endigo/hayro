"""Compute per-document medians and aggregate paired ratios with equal document weight."""
from collections import defaultdict
import csv
from statistics import geometric_mean, median, quantiles
import sys

stages = "first second next zoom tiles".split()
fields = stages + ["rss", "all"]


def read(paths):
    data = defaultdict(lambda: defaultdict(lambda: defaultdict(list)))
    for path in paths:
        with open(path) as stream:
            for row in csv.DictReader(stream):
                doc = data[row["build"]][row["doc"]]
                for key in stages:
                    if int(row[key]):
                        doc[key].append(int(row[key]) / 1e6)
                doc["rss"].append(int(row["rss"]) / 2**20)
                doc["all"].append(sum(int(row[key]) for key in stages) / 1e6)
    return data


def describe(values):
    low, mid, high = quantiles(values, n=4, method="inclusive")
    return f"{mid:.3f} [{low:.3f}, {high:.3f}]"


def compare(data, key, group=None):
    files = sorted(data[base])
    assert files == sorted(data[changed])
    docs = [p for p in files if data[base][p][key] and (not group or p.startswith(group + "-"))]
    if not docs:
        return [], [], "–"
    left, right = ([median(data[b][p][key]) for p in docs] for b in [base, changed])
    ratio = geometric_mean(y / x for x, y in zip(left, right))
    return left, right, f"{(ratio - 1) * 100:+.2f}%"


base, changed, *paths = sys.argv[1:]
data = read(paths)
print("Medians [P25, P75] in ms and MiB, paired geometric mean changes")
for key in fields:
    left, right, delta = compare(data, key)
    if left:
        print(f"{key:<7} {len(left):>3}  {describe(left):>24}  {describe(right):>24} {delta:>8}")
print("                            " + "".join(f"{key:>10}" for key in fields))
for group in sorted({name.split("-")[0] for name in data[base]}):
    print(f"{group:<28}" + "".join(f"{compare(data, k, group)[2]:>10}" for k in fields))
for path in paths:
    session = read([path])
    print(f"{path:<28}" + "".join(f"{compare(session, k)[2]:>10}" for k in fields))
