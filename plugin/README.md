# In Your Way

You type a rough prompt. In Your Way rewrites it as a precise engineering brief, and Claude reads that instead. A strip above the prompt box shows what Claude was given.

It runs in Claude Code: the terminal, the Code tab of the Claude Desktop app, and the VS Code extension. It needs Claude Code 2.1.323 or later. It does not run in ordinary claude.ai chats.

## Try it for one session

    claude --plugin-dir /path/to/in-your-way/plugin

## Install it for every session

    claude plugin marketplace add /path/to/in-your-way/plugin
    claude plugin install in-your-way@in-your-way-local

## Use it

| You type | What happens |
| :- | :- |
| A normal prompt | It is rewritten, then sent |
| `raw: ...` | Sent exactly as typed, this once |
| `sharpen: ...` | Rewritten even if the tool is off or the prompt is short |
| `/sharpen-preview ...` | Shows the rewrite and how long it took, and sends nothing |
| `/sharpen off`, `/sharpen on` | Turns rewriting off or on, and remembers it |
| `/sharpen model sonnet`, `/sharpen model haiku` | Rewrites more carefully, or faster, and remembers it |
| `/sharpen last` | Shows your last prompt as typed and as Claude received it |
| `/sharpen` | Shows whether it is on |

Short replies such as "yes, go ahead", slash commands, and prompts over 8,000 characters (not counting code blocks and pasted text) are never changed.

## What protects your meaning

- Code blocks and pasted text are put back unchanged.
- A rewrite that loses a file name, number, quoted phrase or "don't" is rejected. It is tried once more, and then your own words are sent.
- Claude also receives your original wording, with a note that it wins where the two differ.
- If the rewriting model fails or is slow, your prompt goes out as typed.

## Cost and privacy

Each rewrite is one or two extra model calls on your own Claude plan or API key. The call contains your prompt and up to six recent messages, shortened. Nothing goes to any other service. Change the shortest prompt that is rewritten in `/config`.

## Develop

`npm test` runs the tests with plain Node. The wording rules the model follows are in `instructions.txt`.
