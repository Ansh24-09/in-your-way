"""python3 make_blind_pairs.py old.json new.json seed pairs.json key.json  -- shuffles old and new as X and Y for a blind judge."""
import json, pathlib, random, sys
old, new, seed, pairs, key = sys.argv[1:6]
S = {s["id"]: s for s in json.loads(pathlib.Path(__file__).with_name("samples.json").read_text())}
A, B, rnd = json.load(open(old)), json.load(open(new)), random.Random(int(seed))
P, K = {}, {}
for k in A:
    old_first, s = rnd.random() < .5, S[k]
    K[k] = {"X": "old", "Y": "new"} if old_first else {"X": "new", "Y": "old"}
    P[k] = {"message": s["input"], "conversation": s["conversation"], "facts": s["facts"], "traps": s["traps"],
            "should_stay_unchanged": s["mode"] == "pass", "X": A[k] if old_first else B[k], "Y": B[k] if old_first else A[k]}
json.dump(P, open(pairs, "w"), indent=1, ensure_ascii=False)
json.dump(K, open(key, "w"))
