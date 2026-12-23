# In Your Way

A Claude Code add-on that turns a rough prompt into a precise engineering brief before Claude reads it.

| Folder | What it holds |
| :- | :- |
| [plugin/](plugin/README.md) | The add-on: how to install and use it |
| [chat-skill/](chat-skill/sharpen-prompt/SKILL.md) | A skill that does the same rewrite in normal Claude chats |
| [verifier/](verifier/README.md) | Checks for bugs, failure handling, speed and lost meaning |
| [training/](training/README.md) | Sample prompts, scoring and the rewriting instructions tried |
| [INTERFACE.md](INTERFACE.md) | What the add-on promises to do |

## Status

Version 0.1.10. It uses the same rewriting instructions as 0.1.8, and `/sharpen model sonnet` now switches the rewriting model from the default, haiku.

In live previews of the same 7 prompts, 5 of them picked because an earlier version got them wrong, haiku made a serious mistake in 4 and sonnet in none. That was one run each, scored by one reviewer who knew which model was which. Both took about 1 to 3 seconds. The mistakes were mostly additions the person never asked for, so `/sharpen model sonnet` is the safer choice.

The add-on's own tests pass, using scripted model answers. The verifier reports no failures and one known gap: a lost limit written in a language other than English can go unnoticed if the rewriting model does not report it. Sending a typed prompt straight to Claude was last checked live on an earlier version, in the Code tab of the Claude Mac app.

Version 0.1.9 was withdrawn. In its first two live prompts it invented causes and turned a "maybe" into a requirement. `training/README.md` explains what went wrong and why the test scores missed it.

## Normal Claude chats

The add-on runs only in Claude Code. For normal chats, add `chat-skill/sharpen-prompt/SKILL.md` to Claude as a skill. It does not rewrite every message: it works when you ask, for example "sharpen this: ...". Claude shows the rewritten prompt and then works from it. It has been tried live once, with a good result, and has no automated tests.

## Run the tests

Needs Node.js 22 and Python 3.9 or later.

    cd plugin && npm test
    cd verifier && python3 test_verifier.py
    cd verifier && python3 verify.py plugin ../plugin
