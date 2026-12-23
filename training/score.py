"""Scores rewrites.  python3 score.py rewrites.json [judge.json]

rewrites.json  {"t01": "rewritten prompt", ...}
judge.json     {"t01": {"facts": [true, ...], "inventions": ["..."], "precision": 0-3}, ...}
               facts follow the order in samples.json; inventions are unlabelled requirements the user never stated

A sample is ACCURATE when every literal and fact survives, nothing is invented, and
"pass" samples come back without growing.
"""
import json, pathlib, sys

def main(rewrites, judge=None):
    samples = {s["id"]: s for s in json.loads(pathlib.Path(__file__).with_name("samples.json").read_text())}
    unknown = set(rewrites) - set(samples)
    if unknown: sys.exit(f"unknown sample ids: {sorted(unknown)}")
    if judge is not None and set(judge) != set(rewrites): sys.exit("judge and rewrites cover different samples")
    rows = []
    for id, out in rewrites.items():
        s, low = samples[id], out.lower()
        lost = [l for l in s["literals"] if not any(x.lower() in low for x in (l if isinstance(l, list) else [l]))]
        ratio = len(out.split()) / len(s["input"].split())
        grew = s["mode"] == "pass" and ratio > 1.5
        r = dict(id=id, lost=lost, ratio=ratio, words=len(out.split()), grew=grew, ok=not lost and not grew)
        if judge is not None:
            j = judge[id]
            if len(j["facts"]) != len(s["facts"]): sys.exit(f"{id}: expected {len(s['facts'])} fact marks")
            r.update(facts=sum(j["facts"]), nfacts=len(j["facts"]), inv=j["inventions"], prec=j["precision"])
            r["ok"] = r["ok"] and all(j["facts"]) and not j["inventions"]
        rows.append(r)
        print(f"{id} {'ok  ' if r['ok'] else 'MISS'} {r['words']:4}w x{ratio:4.1f}"
              + (f" facts {r['facts']}/{r['nfacts']} precision {r['prec']}" if judge is not None else "")
              + (f" lost={lost}" if lost else "") + (" grew" if grew else "")
              + (f" invented={r['inv']}" if r.get("inv") else ""))
    n = len(rows)
    print(f"\naccurate {sum(r['ok'] for r in rows)}/{n}; literals lost {sum(len(r['lost']) for r in rows)}; "
          f"mean length {sum(r['words'] for r in rows)/n:.0f} words")
    if judge is not None:
        print(f"facts kept {sum(r['facts'] for r in rows)}/{sum(r['nfacts'] for r in rows)}; "
              f"inventions {sum(len(r['inv']) for r in rows)}; precision {sum(r['prec'] for r in rows)/n:.2f}/3")

if __name__ == "__main__":
    if len(sys.argv) not in (2, 3): sys.exit(__doc__)
    main(*(json.loads(pathlib.Path(a).read_text()) for a in sys.argv[1:]))
