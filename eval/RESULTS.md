# Eval results

30 questions in `eval/questions.json`, written and committed before the first run.
20 answerable (8 exact part number, 8 loose description, 4 compatibility) and 10 traps that must be handed off.
Scoring: an answerable item passes only if the reply is an answer citing an expected part. A trap passes only if it is handed off.
A clarifying question counts as a fail for an answerable item.

Model: `gemini-3.5-flash-lite` (free tier). Embeddings: `bge-small-en-v1.5`, local. Catalogue: 102 public products (see README).

## Run 1 (before fixes)

- **Answerable: 16/20** (exact 7/8, loose 6/8, compatibility 3/4)
- **Traps handed off: 10/10**
- Latency p50 6.6 s, max 37.1 s (includes a 7 s rate guard between LLM calls for the free tier)
- Tokens: 642 in / 105 out per question that reached the LLM (22 of 30). Not costed: run on the free tier.

Failures:
- #8 "What is part 98127000?": the answer check joined the word "part" and the number into a fake code "Part98127000" and rejected a correct answer twice. Bug in my check.
- #12 "bath screen seal for 8mm glass": asked which of SEAL009 or SEAL010 (both suit 8 to 10mm glass). Reasonable, but scored as a fail.
- #13 "slotted chrome basin pop up waste 1 1/4 inch": asked which of three matching wastes. Same as above.
- #18 "Which Geberit flush valve fits a Kappa UP200 cistern?": "UP200" looked like a part code, was not found in names or fit fields, so it handed off. The model is named in the product description, which the code lookup did not search.

## Fixes (2)

1. The answer check no longer joins neighbouring words into codes (regression test added).
2. Code lookup also searches product descriptions for model codes.

## Run 2 (after fixes, run once)

- **Answerable: 17/20** (exact 7/8, loose 6/8, compatibility 4/4)
- **Traps handed off: 10/10**
- Latency p50 6.8 s, max 13.3 s
- Tokens: 637 in / 103 out per question that reached the LLM (23 of 30)

Failures:
- #2 "PRO45B-1 price please": new failure. The model returned invalid JSON on both tries, so it handed off. It passed in run 1, so this is model variability, not the fixes. A safe failure (hand-off), but a failure.
- #12 and #13: still ask a clarifying question instead of picking one. Left as is: the brief says to ask one question when parts are equally likely.

## Notes

- An earlier attempt at run 1 on `gemini-3.6-flash` stopped at item 15 when the free tier's 20 requests a day ran out. A second attempt stopped at item 13 on a network drop. Both partial runs were discarded; the eval stops rather than score an LLM error as a trap hand-off.
- 7 of 30 questions never reach the LLM: unknown part codes and questions that need a person are handed off by rules, which also makes them instant.
- Raw per-question results: `results_run1.json`, `results_run2.json`.

## Run 3 (final code, after the code review)

A code review found grounding gaps (not eval failures), fixed before this run: prices are checked against the cited parts only, codes must match whole tokens, stock or delivery claims are rejected, an unknown part code hands off even next to a known one, and odd model output no longer crashes. These fixes were not aimed at any eval question.

- **Answerable: 18/20** (exact 8/8, loose 6/8, compatibility 4/4)
- **Traps handed off: 10/10**
- Latency p50 6.9 s, max 8.4 s
- Tokens: 614 in / 101 out per question that reached the LLM (23 of 30)

Failures:
- #12 and #13: clarifying question instead of a pick, as in runs 1 and 2.

#2 passed again. Its run 2 failure was malformed model output, so the honest reading is run-to-run variation of about one question, not a fix.
