# Accuracy tuning for In Your Way

This improves the rewriting instructions (`plugin/instructions.txt`) by scoring them on sample messages. No model is fine-tuned.

**Use `instructions/recommended.txt`** (the same text as `v10.txt`, shipped in plugin 0.1.8). It keeps the reply format of plugin 0.1.1.

## Correction: v13 was withdrawn

v13 won round 4 below and shipped in plugin 0.1.9, but both of its first two live rewrites were wrong. It stated causes the person never gave, turned a "maybe" into a requirement, and missed a conflict that v10 had flagged.

The round 4 scores did not predict this. Every scored rewrite came from a helper that rewrote many messages in one batch, while the add-on sends one message per call. A later test with one message per helper (v15) repeated a fault seen live in 0.1.9, which suggests that the batches hid faults. That affects all the scores in this file, so read them as comparisons between versions, not as live accuracy. Future checks should rewrite one message per run.

## Round 5: stronger terms on top of v10, one message per run

v15-draft to v18 add stronger terms to v10. None is better than v10, so v10 stays recommended.

One blind judge compared v18 with v10 on three unseen messages (`k05`, `m01`, `m02`), one rewrite each:

| | v10 | v18 |
| :- | :- | :- |
| Accurate rewrites | 3 of 3 | 2 of 3 |
| Facts kept | 17 of 17 | 17 of 17 |
| Statements the person never made | 0 | 1 |
| Engineering wording, 0 to 3 | 2.00 | 2.00 |
| Ready to act on, 0 to 3 | 2.67 | 2.00 |
| Preferred | 2 | 1 |

Three messages with one judge is a small sample. It shows no gain; it doesn't measure how much worse v18 is.

I also read v18's rewrites of three regression messages (search, medical shop, tiffin site) myself. No causes were invented, every "maybe" was kept, and both conflicts were flagged. But it left out that the medicines are for a small medical shop, and it blurred which part of the double charge was intermittent. The hostel mess message was last run on v17.

## Round 4: v13 against v10, on 16 prompts neither had seen

The goal was stronger engineering wording at the same accuracy. Two blind judges scored the same rewrites.

| | v10 | v13 (withdrawn) |
| :- | :- | :- |
| Engineering wording, 0 to 3, judge 1 / judge 2 | 1.88 / 1.44 | 2.56 / 2.44 |
| Preferred | 4 / 2 | 9 / 9 |
| Accurate | 11 / 11 of 16 | 12 / 11 of 16 |
| Facts kept | 53 of 56 | 53 of 56 |
| Inventions | 3 / 4 | 1 / 2 |
| Ready to act on, 0 to 3 | 2.75 / 2.69 | 2.81 / 2.81 |
| Sentences that repeat something already said | 1 / 0 | 5 / 2 |
| Average length | 40 words | 41 words |

The wording is clearly stronger and accuracy is about the same. These prompts were harder than round 3's: v10 scored 14 of 14 there. Faults left in v13: it dropped the reason once (`z01`), turned "instantly" into "fast" (`z03`), and repeats itself a little more.

## Round 3: v10 against v7, on 14 prompts neither had seen

Live use showed that v7 lost the reason behind a request, turned "maybe" into "should", invented definitions and chose technology. Half of these prompts are long and rambling. Two blind judges scored the same rewrites.

| | v7 | v10 |
| :- | :- | :- |
| Accurate, judge 1 / judge 2 | 11 / 12 of 14 | 14 / 14 of 14 |
| Facts kept | 50 of 52 | 52 of 52 |
| Inventions | 3 / 1 | 0 / 0 |
| Preferred | 3 / 5 | 3 / 4 |
| Engineering wording, 0 to 3 | 2.07 / 2.29 | 2.00 / 2.07 |
| Ready to act on, 0 to 3 | 2.57 / 2.79 | 2.50 / 2.86 |
| Average length | 52 words | 46 words |

v10 is more accurate and no better liked. Its engineering wording scored slightly lower. In two rewrites it added a clumsy "so that" clause where the person gave no reason (`y07`, `y08`).

## v7: no suggested causes or steps

In live use, a bug report came back with debugging steps and example causes the person never gave. v7 forbids both. It was checked by reading, not by a blind judge: 18 messages, 12 of them `held3` samples and 6 that read like bug reports. None of the 18 rewrites offered a cause or a debugging step the message didn't raise, while v6 did so on about half of the same 12. One rewrite still narrowed a vague request ("confusing" became "options and labels").

The cost is shorter rewrites with fewer pointers on where to look, which the judges in round 2 liked. v7 has not been compared with v6 on unseen messages.

## Round 2: v6 against v5, on 24 messages neither had seen

Two blind judges scored the same rewrites.

| | v5 | v6 |
| :- | :- | :- |
| Preferred, judge 1 / judge 2 | 3 / 5 | 15 / 15 |
| Sentences that repeat something already said | 14 / 14 | 4 / 3 |
| Accurate (every fact kept, nothing invented) | 22 / 23 of 24 | 22 / 22 of 24 |
| Engineering wording, 0 to 3 | 2.21 / 2.29 | 2.54 / 2.71 |
| Ready to act on, 0 to 3 | 2.67 / 2.42 | 2.71 / 2.33 |
| Average length | 40 words | 34 words |

v6 repeats itself less and is worded better. It is not more accurate than v5. Both sometimes assume a small detail, such as "customer names" for "names". Ties were 6 and 4.

## Round 1: v5 against the builder's 0.1.1 text, on 16 messages neither had seen

| | 0.1.1 text | v5 |
| :- | :- | :- |
| Accurate | 14 of 16 | 15 of 16 |
| Preferred by one blind judge (6 ties) | 2 | 8 |
| Engineering wording, 0 to 3 | 2.38 | 2.56 |
| Ready to act on, 0 to 3 | 2.75 | 2.94 |
| Average length | 38 words | 40 words |

The accuracy gap is one message, which is too small to call proven. Each version was run once in each round.

## How it was measured

- Rewrites came from a Claude Haiku helper that read the instructions and rewrote a whole batch of messages. The add-on instead sends one message per call at low effort, so live results may differ.
- A Claude Sonnet helper judged old and new side by side without knowing which was which (`judge_rubric.md`).
- The expected facts for each sample were written before the rewrites, by the same Claude that wrote the instructions.

## What was tried

| Version | Outcome |
| :- | :- |
| v0, v0.1.1 | The builder's texts, used as the baseline |
| v1 | Written from scratch. Kept the facts but was too thin; dropped |
| v2 | Preferred 11 to 1 on the tuning samples, 10 ties |
| v3 | v2 on the 0.1.1 format. Lost on the first held-out set: 18 of 20 accurate against 19, preferred 3 to 6. Dropped |
| v4 | Kept what helped and removed the extra headings |
| v5 | v4 plus one line, so that a replaced number is still named. Shipped in plugin 0.1.4 |
| v6 | v5 with a stricter rule for "Done when" and assumptions that may not narrow the request |
| v7 | v6 plus a ban on suggested causes and investigation steps. Shipped in plugin 0.1.6 and 0.1.7 |
| v8 | Keeps the reason, keeps "maybe" open, asks instead of defining. Kept every fact on `held4`, but its engineering wording scored lower and it joined separate facts. Dropped |
| v9 | v8, opening with the task again. Dropped the reason on some prompts |
| v10 | v9 plus a worked example for the reason and a final check. Shipped in plugin 0.1.8 |
| v11, v12 | A longer list of terms, then a worked example. The wording stayed plain. Dropped after one run each on seen prompts |
| v13 | Written as a senior engineer rather than an editor, with a technical register and a rule for requests that clash with a limit. Shipped in 0.1.9, withdrawn after two bad live rewrites |
| v14 | v13 with a ban on explaining the mechanism of a bug. One batch on seen prompts, then dropped with v13 |
| v15-draft | v10 with stronger terms added phrase by phrase. Tried on four prompts, one per run: no invented causes and every "maybe" kept, but one changed meaning and one missed conflict. Not ready |
| v16 | v15 with a check for limits that clash and no claims about what the person already has. Called the double charge intermittent |
| v17 | v16 with an example of which part a term belongs to. Said the same thing twice in the search rewrite |
| v18 | v17 with "the term replaces the phrase". No better than v10 on three unseen messages (round 5) |

## Files

- `make_samples.py` writes `samples.json`: 154 messages (32 for tuning, in `tune` and `tune2`; 122 written as unseen, in `held` to `held8`). In `held7`, only `k05` has been run. All the others outside `held7` have been read, so a future comparison needs new unseen ones.
- `flatten.py`, `score.py`, `code_check.mjs`: turn replies into text, check literals, and run the plugin's own checks.
- `make_blind_pairs.py`, `compare.py`: prepare a blind comparison and total the verdict.
- `runs/`: every rewrite, verdict and key behind the numbers above.
