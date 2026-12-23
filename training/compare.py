"""python3 compare.py verdict.json key.json  -- un-blinds a judge's verdict and totals old against new.

A rewrite is ACCURATE when every fact survives and nothing is invented."""
import json, sys
V, K = (json.load(open(p)) for p in sys.argv[1:3])
if set(V) != set(K): sys.exit("verdict and key cover different samples")
T = {w: dict(accurate=0, facts=0, nfacts=0, inventions=0, precision=0, actionable=0, padding=0, preferred=0) for w in ("old", "new")}
ties = 0
for k, v in V.items():
    for x in "XY":
        t, m = T[K[k][x]], v[x]
        t["accurate"] += all(m["facts"]) and not m["inventions"]
        t["facts"] += sum(m["facts"]); t["nfacts"] += len(m["facts"]); t["inventions"] += len(m["inventions"])
        for f in ("precision", "actionable", "padding"): t[f] += m[f]
        if not all(m["facts"]) or m["inventions"]: print(k, K[k][x], m["facts"], m["inventions"])
    if v["better"] == "tie": ties += 1
    else: T[K[k][v["better"]]]["preferred"] += 1
    print(f"   {k} better: {K[k].get(v['better'], 'tie')} - {v['why']}")
n = len(V)
for w, t in T.items():
    print(f"{w}: accurate {t['accurate']}/{n}, facts {t['facts']}/{t['nfacts']}, inventions {t['inventions']}, "
          f"precision {t['precision']/n:.2f}/3, actionable {t['actionable']/n:.2f}/3, padding {t['padding']}, preferred {t['preferred']}")
print("ties", ties)
