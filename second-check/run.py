import subprocess, sys, statistics as st, glob, os, json, random, math
bins = sys.argv[2].split(","); rounds = int(sys.argv[3]); corpus = sys.argv[1]; H = os.path.dirname(os.path.abspath(__file__)) + "/"
steps = ["first", "again", "zoom", "tiles"]
res = {}; diff = []
for split in ("dev", "held", "new"):
    for f in sorted(glob.glob(f"{corpus}/{split}/*.pdf")):
        k = split + "/" + os.path.basename(f); r = {b: [] for b in bins}; hs = {}
        for i in range(rounds):
            order = bins[i % len(bins):] + bins[:i % len(bins)]
            if i % 2: order = order[::-1]
            for b in order:
                p = subprocess.run([H + b.rstrip("+"), f, "3"], capture_output=True, text=True)
                if p.returncode: hs[b] = "FAIL"; continue
                o = p.stdout.split(); hs[b] = o[0]; r[b].append([float(x) for x in o[1:]])
        if len(set(hs.values())) != 1: diff.append((k, hs))
        if all(r.values()): res[k] = {b: [st.median(c) for c in zip(*v)] for b, v in r.items()}
gm = lambda v: (math.exp(st.mean(map(math.log, v))) - 1) * 100
print("files", len(res), "pixel differences", diff or "none")
for split in ("dev", "held", "new"):
    ks = [k for k in res if k.startswith(split + "/")]
    if not ks: continue
    base = [sum(res[k][bins[0]][s] for k in ks) for s in range(4)]
    print(split, len(ks), "main ms", " ".join(f"{n} {x:.0f}" for n, x in zip(steps, base)))
    for b in bins[1:]:
        print(f"  {b:24}", " ".join(f"{n} {gm([res[k][b][s] / res[k][bins[0]][s] for k in ks]):+.1f}% (sum {(sum(res[k][b][s] for k in ks) / base[s] - 1) * 100:+.1f}%, slower>3%: {sum(res[k][b][s] > 1.03 * res[k][bins[0]][s] for k in ks)})" for s, n in enumerate(steps)))
json.dump(res, open(H + "res-" + sys.argv[4] + ".json", "w"))
