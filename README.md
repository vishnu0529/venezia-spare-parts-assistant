# Spare-parts assistant for Bathroom Spare Parts (AI challenge)

A small assistant that answers customer questions about spare parts using only the product list it is given.
Built for Ross at Venezia as the AI challenge. Not live with customers.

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
COUNT_PLACEHOLDER
robots.txt allows product and category pages and asks for a 10 second crawl delay, which the collector keeps to (`scripts/collect_catalogue.py`).
Facts come only from each page's structured product data (name, part number, brand, description, price inc VAT, URL).
"Fits" is taken only from what the product name says (for example "(for MBSN110N)").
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

EVAL_PLACEHOLDER

## How it is built

- `assistant/search.py`: part-number lookup first (normalised exact match, then prefix such as MB1039 matching MB1039-01 and -02, then model codes named in a product), hybrid search as the fallback.
- `assistant/answer.py`: hand-off rules, prompt, citation and fact check, one retry.
- `assistant/vector_store.py`, `embeddings.py`, `llm_client.py`: adapted from my earlier Proposal Response Assistant (Qdrant local mode, fastembed `bge-small-en-v1.5`, Gemini). That project scored 50/50 on its golden set with 12/12 traps refused.
- Model: `gemini-3.6-flash`. Embeddings run locally.

## Known limits

LIMITS_PLACEHOLDER

## What I would do next with your real catalogue

- Load the full 20,000+ product list from your feed or export instead of a scraped sample, with your own fit and compatibility data.
- Hook stock and order lookups into your order system so those questions get real answers instead of a hand-off.
- Send hand-offs into the advisers' inbox (email or helpdesk) with the candidate parts already attached, so the adviser starts from a shortlist.
- Grow the eval set from real customer questions your advisers already answer.
