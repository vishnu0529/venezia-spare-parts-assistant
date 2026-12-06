# Spare-parts assistant for Bathroom Spare Parts (AI challenge)

A small assistant that answers customer questions about spare parts using only the product list it is given.
Built for Ross at Venezia as the AI challenge. Not live with customers.
Time taken: see [TIMELOG.md](TIMELOG.md).

**Live demo:** https://venezia-spare-parts-assistant-imtzgvygs8wtqpfha6y6rb.streamlit.app/ (no install needed; the first load can take a minute while it builds the search index).

## Screenshots

![Customer chat with a cited answer and a hand-off](docs/2-chat.png)

| Start screen with example questions | Team inbox of hand-offs |
|---|---|
| ![Start screen](docs/1-home.png) | ![Team inbox](docs/3-team-inbox.png) |

The app has three tabs: **Customer chat** (answers with part cards, price and product link, or a clear hand-off), **Team inbox** (every hand-off with its reason and candidate parts, filterable) and **Catalogue** (the products it can answer from).

## What it does

- Finds a part by exact part number or brand code, typed any way ("MB1129", "mb 1129", "mb-1129").
- Finds parts by description ("the cartridge for my Adora Serene basin tap") using hybrid search: meaning-based embeddings plus keyword (BM25) search, fused together.
- Every answer cites the products it came from as `[part number] name`, with the price and a link to the product page.
- Hands the question to the team instead of guessing when:
  - no product matches well enough, or the part number is not in the list;
  - the answer fails the citation check twice;
  - it needs a person: fitting advice, gas or electrics, warranty or refunds, order or delivery status, stock;
  - two parts are equally likely and one clarifying question did not settle it.
- Every hand-off is written to `data/handoffs.jsonl` and shown in the "Team inbox" tab.
- Answers are checked before they are shown: any part number or price in the answer that is not in the cited rows gets it rejected.

## Data source

**Sample of public product pages from bathroomspareparts.co.uk, collected 5 Dec 2026.**
102 products across 5 categories: tap cartridges (27), toilet and cistern parts (25), wastes (18), seals and washers (20), shower parts (12). Brands include Mira, Geberit, Adora, Fluidmaster and Hansgrohe.
robots.txt allows product and category pages and asks for a 10 second crawl delay, which the collector keeps to (`scripts/collect_catalogue.py`).
Facts come only from each page's structured product data (name, part number, brand, description, price inc VAT, URL).
"Fits" comes only from what the product name or description says (for example "(for MBSN110N)" or "Kappa UP200").
Prices may have changed since collection. This is not Venezia's full catalogue.

## How to run

```bash
python -m venv .venv && .venv/bin/pip install -r requirements.txt
cp .env.example .env   # add a Gemini key (GOOGLE_API_KEY)
.venv/bin/python -m assistant.ingest && .venv/bin/streamlit run app.py
```

Terminal only: `.venv/bin/python -m assistant.answer "cartridge for an Adora Serene basin tap"`.
Tests (no key needed): `.venv/bin/python -m pytest`.
Eval: `.venv/bin/python eval/run_eval.py run1`.

## Eval results

30 questions written before the first run (`eval/questions.json`): 20 answerable, 10 traps that must be handed off.
Full write-up with every failure: [eval/RESULTS.md](eval/RESULTS.md).

| Run | Answerable (correct part cited) | Traps handed off | Latency p50 |
|---|---|---|---|
| 1, before fixes | 16/20 | 10/10 | 6.6 s |
| 2, after 2 fixes | 17/20 | 10/10 | 6.8 s |
| 3, final code after code review | 18/20 | 10/10 | 6.9 s |

Final run failures: two loose questions where it asked a clarifying question between two or three equally good matches instead of picking one. In run 2 one part-number question also handed off because the model returned malformed output twice; it passed in runs 1 and 3, so expect about one question of variation between runs.
No trap got an invented part, price or answer.
Latency includes a 7 second gap between model calls to stay inside the free tier. About 640 tokens in and 100 out per question that reaches the model.

Example from the demo:

> **Customer:** I need a cartridge for my Adora Serene basin tap
> **Assistant:** For your Adora Serene basin tap, we have [MB1023] Adora Serene Basin Cartridge (for MBSN110N) MB1023 which is priced at £14.00 inc VAT.
> Cited: **[MB1023]** Adora Serene Basin Cartridge (for MBSN110N) MB1023, £14.00, product page link
>
> **Customer:** Where is my order 448812?
> **Assistant:** I can't answer that reliably from our product list, so I've passed your question to our spare-parts team. One of our technical advisers will get back to you.
> Team inbox: "Where is my order 448812?", reason: needs a person: order or delivery status

## How it is built

- `assistant/search.py`: part-number lookup first (normalised exact match, then prefix such as MB1039 matching MB1039-01 and -02, then model codes named in a product), hybrid search as the fallback.
- `assistant/answer.py`: hand-off rules, prompt, citation and fact check, one retry.
- `assistant/vector_store.py`, `embeddings.py`, `llm_client.py`: adapted from my earlier Proposal Response Assistant (Qdrant local mode, fastembed `bge-small-en-v1.5`, Gemini). That project scored 50/50 on its golden set with 12/12 traps refused.
- Model: `gemini-3.5-flash-lite` (Gemini free tier). Embeddings run locally.

## Known limits

- 102 products, not 20,000. Search quality on the full range is not measured.
- 30 test questions written by me, not real customer messages.
- Uses a small free model (`gemini-3.5-flash-lite`). It occasionally returns malformed output; that becomes a hand-off, not a wrong answer. The free tier also limits calls per day.
- "Fits" data is thin: only what product names and descriptions say. Real compatibility data would make "does X fit Y" much stronger.
- The rules that send installation, gas, refunds, orders and stock to a person are keyword based, so they can miss unusual wording or catch a harmless question.
- Not live with customers. No login, no rate limiting, single user. The Team inbox tab is open to anyone using the app; in production it would sit behind staff login.

## What I would do next with your real catalogue

- Load the full 20,000+ product list from your feed or export instead of a scraped sample, with your own fit and compatibility data.
- Hook stock and order lookups into your order system so those questions get real answers instead of a hand-off.
- Send hand-offs into the advisers' inbox (email or helpdesk) with the candidate parts already attached, so the adviser starts from a shortlist.
- Grow the eval set from real customer questions your advisers already answer.
