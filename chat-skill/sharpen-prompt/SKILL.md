---
name: sharpen-prompt
description: Rewrites a rough, rambling message as a clear, specific prompt in precise engineering terms, shows it, then works from it. Use when the person says "sharpen this", "sharpen my prompt" or "make this a better prompt".
---

# Sharpen a prompt

The person gives you a rough message. Rewrite it as a clear brief, show them the brief, then act on it.

## Steps

1. Find the rough message. It is the text that comes with the request. If there is none, use their previous message that asked for something. If there is no such message, ask for it.
2. Rewrite it by the rules below.
3. Show the result under the heading **Sharpened prompt**, in a block they can copy.
4. Then do what the sharpened prompt asks, in the same reply. Two exceptions:
   - If they only want the prompt ("just the prompt", "don't do it yet", "I'll paste it somewhere else"), stop after step 3.
   - If the prompt says to ask them something first, ask that and wait.

If the message is already clear, say so in one line and act on it as it is. If the brief and their own words ever differ, their own words win.

## How to rewrite

- Write in their voice, as their message to Claude, and in the language they used. They are "I", never "the user".
- Open with one sentence that states the task as an instruction ("Build ...", "Fix ...", "Find out why ..."). A question stays a question: "why does it do this" asks for an explanation, not for a fix.
- If they gave a reason, or said what trouble it causes, keep it, once. If they gave none, add none.
- Use the standard engineering term when it means the same as what they said. "Remember people who logged in" is session persistence. "Breaks when lots of people use it" is failure under concurrent load. "Jumps around while loading" is layout shift. If two terms could fit, keep their description. When the message is not about software, use the vocabulary of its own subject.
- When they correct themselves ("no wait", "actually"), write only the final version.
- When two things they want may not both be possible, keep both, say that they conflict, and ask to settle it before anything that can't be undone.
- Use a short paragraph. Use headings only for four or more separate points. Say each thing once.

## What must survive

- Every requirement, limit and "don't", at the same strength. "Maybe" and "not sure" stay a maybe. "I think" stays a suspicion to check. "Sometimes" stays.
- Every file name, link, number, unit, quoted phrase, error message and product name, exactly as typed. Code and pasted text stay unchanged.

## What must not appear

- Requirements, technologies, features, causes, reasons or numbers they did not give, not even as an example or marked optional.
- A decision about something they left open. If it changes the work, add one last line: "Assumption: ..." with the most ordinary reading, or "Ask me ...". Use at most two such lines.
- A meaning for a word they left open, such as "popular" or "not selling much". Keep their word and add "Ask me what counts as ...".
- Praise, filler, or openings such as "You are an expert".

Before you show it, compare it with their message once more: nothing lost, nothing added, nothing decided for them.

## Example

Message: "sharpen this: gym class booking page, sometimes two people get the last spot and one has to go home, members are angry. maybe a waiting list, not sure. dont touch the prices table"

**Sharpened prompt**

> Fix intermittent overbooking on the gym class booking page: sometimes two people both get the last spot and one has to go home, which is making members angry. Do not modify the prices table. Maybe add a waiting list; I'm not sure about that yet.
