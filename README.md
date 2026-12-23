# In Your Way

A Claude Code add-on that turns a rough prompt into a precise engineering brief before Claude reads it.

| Folder | What it holds |
| :- | :- |
| [plugin/](plugin/README.md) | The add-on: how to install and use it |
| [verifier/](verifier/README.md) | Checks for bugs, failure handling, speed and lost meaning |
| [training/](training/README.md) | Sample prompts, scoring and the rewriting instructions tried |
| [INTERFACE.md](INTERFACE.md) | What the add-on promises to do |

## Status

Version 0.1.7. The add-on's own tests pass, using scripted model answers. The verifier reports no failures and one known gap: a lost limit written in a language other than English can go unnoticed if the rewriting model does not report it. Version 0.1.5 has rewritten typed prompts in the Code tab of the Claude Mac app. Version 0.1.7 loads there without errors, but its strip above the prompt box has not been seen in the app yet.

## Run the tests

Needs Node.js 22 and Python 3.9 or later.

    cd plugin && npm test
    cd verifier && python3 test_verifier.py
    cd verifier && python3 verify.py plugin ../plugin
