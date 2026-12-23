# In Your Way

A Claude Code add-on that turns a rough prompt into a precise engineering brief before Claude reads it.

| Folder | What it holds |
| :- | :- |
| [plugin/](plugin/README.md) | The add-on: how to install and use it |
| [verifier/](verifier/README.md) | Checks for bugs, failure handling, speed and lost meaning |
| [training/](training/README.md) | Sample prompts, scoring and the rewriting instructions tried |
| [INTERFACE.md](INTERFACE.md) | What the add-on promises to do |

## Status

Version 0.1.8. The add-on's own tests pass, using scripted model answers. The verifier reports no failures and one known gap: a lost limit written in a language other than English can go unnoticed if the rewriting model does not report it. It has rewritten prompts in the Code tab of the Claude Mac app, and the strip above the prompt box appears there.

Version 0.1.9 was withdrawn. In its first two live prompts it invented causes and turned a "maybe" into a requirement. The instructions it used are still in `training/`, where they are marked as recommended; do not use them.

## Run the tests

Needs Node.js 22 and Python 3.9 or later.

    cd plugin && npm test
    cd verifier && python3 test_verifier.py
    cd verifier && python3 verify.py plugin ../plugin
