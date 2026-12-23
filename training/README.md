# Accuracy tuning for In Your Way

This improves the rewriting instructions (`plugin/instructions.txt`) by scoring them on sample messages. No model is fine-tuned.

**Use `instructions/recommended.txt`** (the same text as `v5.txt`). It keeps the reply format of plugin 0.1.1.

## Result on 16 messages neither version had seen

| | Builder's 0.1.1 text | Recommended |
| :- | :- | :- |
| Accurate (every fact kept, nothing invented) | 14 of 16 | 15 of 16 |
| Preferred by the blind judge (6 ties) | 2 | 8 |
| Engineering wording, 0 to 3 | 2.38 | 2.56 |
| Ready to act on, 0 to 3 | 2.75 | 2.94 |
| Average length | 38 words | 40 words |

The accuracy gap is one message, which is too small to call proven. The preference gap is the stronger sign. Each version was run once.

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
| v5 | v4 plus one line, so that a replaced number is still named. Recommended |

## Files

- `make_samples.py` writes `samples.json`: 58 messages (22 `tune`, 20 `held`, 16 `held2`). All have now been read, so a future comparison needs new unseen ones.
- `flatten.py`, `score.py`, `code_check.mjs`: turn replies into text, check literals, and run the plugin's own checks.
- `make_blind_pairs.py`, `compare.py`: prepare a blind comparison and total the verdict.
- `runs/`: every rewrite, verdict and key behind the numbers above.
