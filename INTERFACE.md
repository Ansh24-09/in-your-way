# In Your Way: interface (v0.1.10)

Form: a Claude Code **mod** (a plugin with a hooks module). Its `prompt.submit` hook can replace the prompt text, which a `UserPromptSubmit` settings hook cannot. Docs: https://code.claude.com/docs/en/plugins/mods/events.md, "Rewrite or add to a prompt". There are no settings hooks and no skills.

## Input and output

In: the text the person submits. Out, one of:

| Outcome | Prompt text Claude gets | Extra context |
| :- | :- | :- |
| Rewritten | The brief | One note holding the original wording, which wins on conflict |
| Passed or failed | The original, byte for byte (less a `raw:`/`sharpen:` prefix) | None |

It never blocks a prompt. Every failure sends the original.

## Controls

- Off / on: `/sharpen off`, `/sharpen on` (remembered across sessions). `/sharpen` shows state.
- Skip once: start with `raw:`. Force once: start with `sharpen:`. A mistyped command such as `/sharpen-I want...` is treated the same way.
- Choose the rewriting model: `/sharpen model haiku` or `/sharpen model sonnet` (remembered; overrides the `model` option).
- See a rewrite without sending: `/sharpen-preview <text>`. The last line names the model and the seconds it took.
- See what was sent: a strip above the prompt box (`AbovePrompt`) shows the rewrite, or why the prompt went out as typed. `/sharpen last` prints both wordings. The app itself may go on showing the message as typed.
- Options: `auto_sharpen` (true), `model` ("haiku"), `min_words` (3).

## Never rewritten

Slash commands; prompts not typed by a person (notifications, schedules, other sessions or plugins); messages another app wrapped whole in its own tag; replies made only of words like "yes go ahead"; fewer than `min_words` words; over 8,000 characters after code blocks and pasted text are lifted out. The model may also answer "unchanged".

## Rewriting model and its instructions

- Instructions: `plugin/instructions.txt`, plain text, read on every rewrite and sent as the system prompt.
- Model: the alias `haiku`, effort `low`, max 4096 output tokens, timeout 20 s, then 12 s for the one retry.
- User message: `buildPrompt()` in `plugin/hooks/lib/rewrite.js`: optional `<conversation>`, then `<message>`, then optional `<block_previews>`.
- Reply: JSON `{"action": "rewrite" | "unchanged", "prompt": string, "limits": [{"said": string, "kept": string}]}`, held to a schema where the provider supports one. Any replacement instructions must keep this format and the `[[BLOCK_1]]` marker rule.

## Checks on a rewrite

`findLosses(original, rewrite, limits, choiceCount)` in `plugin/hooks/lib/fidelity.js` lists lost literals (paths, files, identifiers, links, numbers, flags, quoted text) and lost limits. `limits` pairs the person's exact words (`said`) with the exact words that carry the limit in the rewrite (`kept`). Quotes are compared without case, apostrophes or punctuation. An entry whose `kept` is not in the rewrite, or is a single short word, is a loss. English prohibitions with no entry of their own come from `findUnreported`. `orders` (a clause that opens with "don't"; "and don't", "never", "should not" or "without" before an action verb such as touch, change or delete; "must not"; "avoid") count as losses. `maybe` (the same words before other verbs, as in "never loads") can also describe a bug, so they cause the one retry, and the second reply is accepted if it still reports none. `choiceCount` is the length of a numbered list in Claude's last message: small numbers that pick from it ("do 2 and 3") may be replaced by the items' names. A limit in another language that the model fails to report is not caught. Plain-letter acronyms are not checked. Losses cause one retry, then the original is sent. Over `1200 + 4 x original` characters is rejected as padding. It cannot detect invented requirements or changed meaning.

## Run it directly

Text in, text out, through the real hooks with a stand-in for Claude Code. No sign-in needed; you supply the model's replies:

    echo '{"text":"the login thing breaks with lots of users","replies":[{"action":"rewrite","prompt":"Fix the login failure under concurrent load."}]}' | node plugin/dev/run.mjs

Prints JSON: `text`, `context`, `requests` (what the model was sent), `toasts`. With no `replies`, the model call fails. Optional keys: `options`, `store` (`{"enabled": false}`), `messages`, `event` (e.g. `{"origin":{"kind":"peer"}}`, `{"command":{"name":"x","args":""}}`), `deny` (`{"store":true}`, `{"fs":true}`). Malformed input exits 2.

Unit tests: `cd plugin && npm test`. Static check: `claude plugin validate --strict plugin`.

`claude plugin test` reports that hooks modules are turned off in these containers, so a live load has to happen on a machine where mods are allowed.
