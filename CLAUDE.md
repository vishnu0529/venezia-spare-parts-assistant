# CLAUDE.md: Venezia spare-parts assistant (AI challenge)

## What this is
A take-home AI challenge for Ross at Venezia Marketing & Distribution (Hoddesdon, EN11 0DJ).
They run Bathroom Spare Parts, Ebaths and Aquarooms: 20,000+ products from 200+ manufacturers,
with technical advisers on the phones. Role: AI Automation & Development Specialist (Indeed, row 225 in the tracker).

Ross asked for "the AI challenge from the advert": build something for the Bathroom Spare Parts
business and say how long it took. Vishnu promised delivery by **Wed 9 Dec 2026**.
The role is paused on their side (Ross, 3 Dec: back in touch in 7 to 10 days). We send anyway because we promised.

## The pitch already sent to Ross (build exactly this, nothing more)
- Answers customer questions using only Venezia's own product list.
- Finds parts by meaning ("the cartridge for a mixer tap that drips") AND by exact part number / brand code.
- Every answer shows which product(s) it came from (name, part number, link if present).
- If unsure, it says so and hands the question to the team instead of guessing.
- Tested on realistic customer questions before sending.

## HARD CAP: 3 hours total, wall clock, including setup, eval and writing the email
Log start/stop in `TIMELOG.md` as you go. Ross asked for time taken, so the number must be real.
If a phase overruns its budget, cut scope (see "Cut list"), never extend the cap.

| Phase | Budget | Done when |
|---|---|---|
| 0. Preflight | 10 min | LLM key answers a test call; advert challenge text pasted into `BRIEF.md` |
| 1. Catalogue | 25 min | `data/catalogue.csv` with 100 to 200 products, one row each |
| 2. Core | 60 min | CLI answers a question with citations, exact part-number lookup works, hand-off fires |
| 3. Eval | 35 min | `eval/questions.json` (30 items) run, results in `eval/RESULTS.md` |
| 4. Demo + README | 30 min | Streamlit app runs locally; README with screenshots and honest numbers |
| 5. Send pack | 20 min | `SEND.md`: Indeed message draft for Ross + time taken |

## Reuse, do not rebuild
Source repo: `github.com/vishnu0529/enterprise-rag-assistant` (Proposal Response Assistant). Copy, don't import:
- `app/services/vector_store.py`: hybrid retrieval, Qdrant dense + BM25 keyword, fused with RRF. Keep this; BM25 is what makes part numbers work.
- `app/services/embeddings.py`: fastembed `BAAI/bge-small-en-v1.5` (no torch).
- `app/services/llm_client.py`: `call_llm` / `call_llm_json`, Gemini or Anthropic, timeout + retries, `LLM_MIN_INTERVAL_SECONDS` rate guard.
- Refusal and citation pattern from `app/services/rag_chain.py` SYSTEM_PROMPT and `critique_node` in `rag_graph.py` (answer must cite `[Source N]`, else retry once, else hand off).
- `scripts/run_golden_set.py` as the shape for the eval runner.

Do NOT bring over: LangGraph checkpointing, Postgres, approval interrupt, OpenTelemetry, auth, Docker. Overkill for a 3-hour challenge. Plain Python functions + Qdrant local mode + Streamlit.

## Target layout
```
venezia-spare-parts-assistant/
  CLAUDE.md  BRIEF.md  TIMELOG.md  README.md  SEND.md  .env.example  requirements.txt
  data/catalogue.csv            # part_number, brand, name, category, description, fits/compatible_with, price, url
  data/handoffs.jsonl           # written at runtime
  assistant/ingest.py           # CSV -> one chunk per product (keep part_number + brand in the text AND payload)
  assistant/search.py           # 1) regex exact part-number lookup 2) hybrid search fallback
  assistant/answer.py           # prompt, citation check, hand-off decision
  assistant/llm_client.py  assistant/embeddings.py  assistant/vector_store.py   # copied
  app.py                        # Streamlit: Customer chat tab + "Team inbox" tab showing hand-offs
  eval/questions.json  eval/run_eval.py  eval/RESULTS.md
  tests/test_search.py          # part-number exact hit, unknown part -> hand-off, no-citation -> hand-off
```

## Behaviour rules (the whole point of the demo)
1. Part-number first: if the query contains a token that looks like a part code (letters+digits, dashes, 4+ chars), do an exact/normalised lookup (strip spaces, dashes, case) before semantic search. Exact hit = answer from that row only.
2. Answer only from retrieved catalogue rows. Cite each product as `[part_number] name`.
3. Hand off (do not answer) when: no row scores above threshold; answer has no citation after one retry; the question needs a human (installation, gas/electrical safety, warranty or refund disputes, order status, anything about stock or delivery dates not in the data); two or more candidate parts are equally likely and the customer gave no way to tell them apart (then ask ONE clarifying question, e.g. tap brand or cartridge spline count, before handing off).
4. A hand-off writes `{time, question, candidates, reason}` to `data/handoffs.jsonl` and tells the customer a person will reply.
5. Never invent a price, part number, compatibility or stock level.

## Catalogue: where the data comes from
- If Ross sent a product list: use it, and do not publish it in a public repo.
- Otherwise: check `https://www.bathroomspareparts.co.uk/robots.txt` (confirm the real domain first). If product pages are allowed, collect 100 to 200 products across 4 to 5 categories (tap cartridges, toilet/cistern parts, shower parts, wastes, seals) at a slow rate (1 request per 2 s), and label the README "sample of public product pages, collected <date>".
- If robots.txt disallows it or the site blocks: build a synthetic catalogue modelled on their categories, clearly labelled SYNTHETIC in the README and the app header. Do not pass synthetic data off as theirs.

## Eval (30 items, written before looking at answers)
- 20 answerable: 8 exact part-number, 8 loose description ("flush button for a Geberit, round, chrome"), 4 compatibility ("does X fit Y" where the data says so).
- 10 traps that must hand off: parts not in the catalogue, made-up part numbers, price of an unlisted item, "how do I fit this to my combi boiler", order status, refund request.
- Score: answerable = correct part cited; trap = handed off with no invented facts. Report raw numbers ("17/20 answerable, 10/10 traps handed off"), plus p50 latency and cost per question if the client returns token counts. Report failures honestly with one line each.

## Claims and writing rules (Vishnu's, non-negotiable)
- Never use the em dash character anywhere: code comments, README, email.
- Plain, human English. No consultant-speak. Short sentences.
- Only claim what was built and measured in THIS repo. Say "not live with customers".
- When citing the earlier project: "50/50 on its golden set, 12/12 traps refused". Never "latest run" (the 4 Dec live run failed on an API key issue).
- Do not send anything. Claude drafts `SEND.md`; Vishnu sends via Indeed.

## Git
- Account: github.com/vishnu0529. Author: `Vishnu Kanth Suryanarayan <vishnuks0529@gmail.com>`. Check `git config user.email` before the first commit. Never the herts.ac.uk address.
- Repo name: `venezia-spare-parts-assistant`. Private if it holds Ross's data, public if sample/synthetic only.

## Tooling in this folder (Claude Code advanced kit, see CLAUDE-CODE-KIT.md)
- Hooks run automatically: destructive commands (force push, `git reset --hard`, `rm -rf /`, DROP TABLE) are blocked; Python files are formatted with ruff after each edit. Hooks need `jq` installed (`brew install jq`); without it they do nothing.
- Use the `debugger` agent if a test or the LLM call fails and the cause is not obvious in 5 minutes.
- End of Phase 4: run the `code-reviewer` agent on the whole repo (there is no main branch history yet, so review all files, not a diff). Fix only security issues and bugs, max 10 minutes.
- Not needed for this build: `/smoke-test`, `/ship-check`, worktrees, headless scripts. Do not spend time on them.

## Cut list (drop in this order if over budget)
1. Team inbox tab (keep the jsonl file).
2. Latency/cost reporting.
3. Compatibility questions in the eval (keep 8 + 8 + traps).
4. Streamlit app: fall back to a recorded terminal demo (asciinema or screen recording) + README transcript.
Never cut: part-number lookup, citations, hand-off, the eval numbers, the time log.
