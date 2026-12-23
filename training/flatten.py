"""python3 flatten.py replies.json out.json  -- turns {"id": {"action","prompt"}} into {"id": text Claude would get}."""
import json, pathlib, sys
inputs = {s["id"]: s["input"] for s in json.loads(pathlib.Path(__file__).with_name("samples.json").read_text())}
replies = json.loads(pathlib.Path(sys.argv[1]).read_text())
out = {k: (v["prompt"].strip() if v["action"] == "rewrite" else inputs[k]) for k, v in replies.items()}
pathlib.Path(sys.argv[2]).write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n")
print("unchanged:", [k for k, v in replies.items() if v["action"] != "rewrite"])
