# Verifier for "in your way"

Needs Python 3.9 or later and Node.js 22 or later, on macOS or Linux. No packages to install.

```
python3 verify.py plugin ../plugin          # code, hooks, bad input, speed
python3 verify.py plugin ../plugin --live   # also has Claude do real rewrites
python3 verify.py rewrite before.txt after.txt   # compare one rewrite with its original
python3 test_verifier.py                    # tests of the verifier itself
```

Exit code 0 means no failures. Warnings do not fail the run. Add `--json` for machine-readable results.

`plugin` runs the plugin's code on your computer with your permissions, not in a sandbox. Only use it on a plugin you trust.

`--live` needs Claude Code to be signed in, and it uses your plan or API credit. It runs 8 prompts once with the plugin and once without; `--runs 3` gives steadier results. A second model judges whether the meaning was kept.

## What it checks

- Plugin: strict validation, script syntax, leaked secrets.
- Hooks: crashes, timeouts, blocked messages, broken output, output over Claude Code's 10,000-character limit, shell injection, and noise on short replies such as "yes".
- Mod: what is left alone, falling back to the original text on every failure, good rewrites wrongly rejected, lost details let through, code blocks, on/off controls. The model's answers are scripted.
- Speed: a warning if a hook typically adds more than 1 second to each message.
- Meaning: lost names, numbers, paths and "don't"s, technologies or numbers the user never gave, too little structure or engineering vocabulary, and padding.

## Limits

`--live` has not been run yet: it needs a signed-in Claude Code that allows mods. Expect it to need adjusting on first use.

The meaning rules are pattern-based. They can miss a subtle change of meaning, or reject a correct but unusual wording. `--live` covers that better. The rules have been tested on hand-written rewrites only.

One warning is expected: a limit written in a language other than English is only protected when the rewriting model reports it.

`cases.json` holds the rough prompts and what each rewrite must keep.
