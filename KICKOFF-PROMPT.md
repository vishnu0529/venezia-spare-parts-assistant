# Kickoff prompt for Claude Code (paste as the first message)

Put CLAUDE.md in an empty folder `~/code/venezia-spare-parts-assistant`, open Claude Code there, then paste everything below the line.

---

Read CLAUDE.md fully before doing anything. We are building the Venezia spare-parts assistant under a hard 3-hour wall-clock cap. Start the clock now: write the current time as "Start" in TIMELOG.md and log the start and end of every phase.

Work phase by phase. At the end of each phase, stop and show me a 3-line status (done / time used / anything blocking) before moving on. If a phase hits its budget, tell me and apply the cut list; do not quietly overrun.

Phase 0, Preflight (10 min)
1. Check git identity is vishnuks0529@gmail.com, init the repo, add .gitignore (.env, qdrant_data/, data/handoffs.jsonl).
2. Copy vector_store.py, embeddings.py, llm_client.py from github.com/vishnu0529/enterprise-rag-assistant (shallow clone to /tmp). Trim them to what we need, keep the hybrid BM25 + dense RRF search.
3. Make one real LLM test call with my key from .env. If it fails (quota, key, credits), stop and tell me; do not continue on a broken key.
4. Ask me to paste the challenge text from the Indeed advert into BRIEF.md. If it asks for something different from CLAUDE.md, follow the advert and tell me what changed.

Phase 1, Catalogue (25 min)
Follow the "Catalogue" section of CLAUDE.md exactly: Ross's list if I have it, otherwise check robots.txt and collect a small public sample politely, otherwise synthetic and labelled. Show me 5 sample rows and the category counts.

Phase 2, Core (60 min)
Build ingest, search (part-number exact lookup first, hybrid fallback) and answer (citations, one retry, hand-off rules 1 to 5). Write the 3 tests in tests/test_search.py and make them pass. Then run 5 example questions in the terminal and show me the answers and any hand-offs.

Phase 3, Eval (35 min)
Write eval/questions.json (30 items per CLAUDE.md) BEFORE running it. Run it, write eval/RESULTS.md with raw numbers and one line per failure. Fix at most the 2 most important failures, re-run once, report both runs. Do not tune questions to pass.

Phase 4, Demo + README (30 min)
Streamlit app.py: chat tab, each answer showing cited parts; Team inbox tab listing hand-offs. README: what it does, how to run it (3 commands), data source label, eval numbers, known limits, what I would do next with their real catalogue (full 20k products, stock/order system hook, adviser inbox). Commit and push.

Phase 5, Send pack (20 min)
Write SEND.md: a short Indeed reply to Ross (under 150 words, plain English, no em dash) with the repo link, how to run it, the measured eval numbers, the exact time taken from TIMELOG.md, and one line offering to run it on their real product list. Do not send it. Stop the clock in TIMELOG.md and give me the total.

Rules for the whole session: no em dash anywhere, only claim what this repo measured, never invent product facts, nothing is sent or published without my yes.
