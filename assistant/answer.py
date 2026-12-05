"""Answer a customer question from the catalogue, or hand it to the team.

Rules (from CLAUDE.md):
1. Part number first (search.py).
2. Answer only from retrieved rows, cite each product as [part_number] name.
3. Hand off when nothing relevant is found, when the answer has no valid
   citation after one retry, when the question needs a person, or when
   several parts fit equally and one clarifying question did not settle it.
4. A hand-off is logged to data/handoffs.jsonl.
5. Never invent a price, part number, compatibility or stock level: the
   answer is checked for codes and prices that are not in the cited rows.
"""

import json
import re
import sys
import time
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from pathlib import Path

from assistant.ingest import FIELDS
from assistant.search import code_tokens, find_parts, normalise

HANDOFF_LOG = Path(__file__).resolve().parent.parent / "data" / "handoffs.jsonl"

# Cosine similarity below this on the best hybrid hit means "nothing relevant".
DENSE_MIN = 0.70

HANDOFF_MESSAGE = (
    "I can't answer that reliably from our product list, so I've passed your "
    "question to our spare-parts team. One of our technical advisers will get "
    "back to you."
)

# Questions a person must handle, whatever the catalogue says.
HUMAN_TOPICS = [
    (
        r"\b(install|installing|installation|fitting instructions|how (do|can|should) i (fit|install|replace|connect|change))\b",
        "installation advice",
    ),
    (
        r"\b(boiler|combi|gas|electrician|electrical work|wiring|rewire|fuse|isolat\w*)\b",
        "gas or electrical safety",
    ),
    (
        r"\b(warrant\w*|guarantee\w*|refund\w*|return (it|this|the|my)|returns|send it back|money back|complain\w*)\b",
        "warranty, returns or refunds",
    ),
    (
        r"\b(my order|order (status|number)|tracking|dispatch\w*|deliver\w*|arrive|courier|parcel)\b",
        "order or delivery status",
    ),
    (
        r"\b(in stock|stock|availability|back in)\b",
        "stock or availability",
    ),
]

SYSTEM_PROMPT = """You are the parts assistant for Bathroom Spare Parts (Venezia).
You answer customer questions using ONLY the catalogue rows given to you.

Rules:
- Cite every product you mention as [PART_NUMBER] followed by its name, exactly as in the rows.
- Only state facts that appear in the rows: names, part numbers, prices, sizes, what it fits.
- Never guess compatibility. Say a part fits something only if its row says so.
- Never mention stock, delivery times or fitting advice.
- If one row clearly answers the question, use status "answer".
- If two or more rows are equally likely and the customer gave no way to tell them apart,
  use status "clarify" and ask ONE short question that would separate them
  (for example tap model, clockwise or anti-clockwise close, size).
- If none of the rows answers the question, use status "handoff". Do not stretch.

Reply as JSON:
{"status": "answer" | "clarify" | "handoff",
 "answer": "short plain-English reply to the customer with [PART_NUMBER] citations",
 "cited_parts": ["PART_NUMBER", ...],
 "reason": "one line on why, for the team"}"""


@dataclass
class Reply:
    status: str  # answer | clarify | handoff
    text: str
    cited: list[dict] = field(default_factory=list)
    reason: str = ""
    search_mode: str = ""
    candidates: list[str] = field(default_factory=list)
    latency_s: float = 0.0
    prompt_tokens: int = 0
    completion_tokens: int = 0


def needs_human(question: str) -> str | None:
    q = question.lower()
    for pattern, topic in HUMAN_TOPICS:
        if re.search(pattern, q):
            return topic
    return None


def log_handoff(question: str, candidates: list[str], reason: str) -> None:
    HANDOFF_LOG.parent.mkdir(exist_ok=True)
    record = {
        "time": datetime.now(UTC).isoformat(timespec="seconds"),
        "question": question[:500],
        "candidates": candidates,
        "reason": reason,
    }
    with HANDOFF_LOG.open("a") as f:
        f.write(json.dumps(record) + "\n")


def _format_rows(rows: list[dict]) -> str:
    blocks = []
    for r in rows:
        lines = [f"[{r['part_number']}] {r['name']}", f"Brand: {r['brand']}"]
        if r.get("description") and r["description"] != r["name"]:
            lines.append(f"Details: {r['description']}")
        if r.get("compatible_with"):
            lines.append(f"Fits: {r['compatible_with']}")
        if r.get("price"):
            lines.append(f"Price: £{r['price']} inc VAT")
        blocks.append("\n".join(lines))
    return "\n\n".join(blocks)


def check_answer(text: str, cited: list[str], rows: list[dict]) -> str | None:
    """Return a problem description, or None if the answer is grounded."""
    by_part = {normalise(r["part_number"]): r for r in rows}
    if not cited:
        return "no citation"
    for part in cited:
        if normalise(part) not in by_part:
            return f"cited {part}, which was not retrieved"
        if f"[{part}]".upper() not in text.upper():
            return f"{part} listed but not cited in the text"
    cited_rows = [by_part[normalise(p)] for p in cited]
    for token in re.findall(r"\[([^\]]+)\]", text):
        if normalise(token) not in {normalise(p) for p in cited}:
            return f"bracketed [{token}] is not a cited part"
    # Whole-token match, so a cut-down "MB103" from "MB1039" does not pass.
    known = set()
    for r in rows:
        known.add(normalise(r["part_number"]))
        row_text = " ".join(str(r.get(k, "")) for k in FIELDS)
        known.update(normalise(t) for t in code_tokens(row_text, join_pairs=False))
    # Prices are checked below; Mira-style codes like 928.19 look like prices.
    for code in code_tokens(re.sub(r"£\s*\d+(?:\.\d{1,2})?", " ", text), join_pairs=False):
        if normalise(code) not in known:
            return f"mentions {code}, which is not in the cited rows"
    prices = {r["price"].strip() for r in cited_rows if r.get("price")}
    for price in re.findall(r"(?:£|GBP)\s*(\d+(?:\.\d{1,2})?)|(\d+(?:\.\d{1,2})?)\s*(?:pounds|GBP)", text, re.I):
        value = float(price[0] or price[1])
        if not any(abs(value - float(p)) < 0.005 for p in prices):
            return f"mentions a price of {value:.2f} that is not on the cited parts"
    if re.search(r"\b(in stock|out of stock|next day|deliver\w*|dispatch\w*)\b", text, re.I):
        return "mentions stock or delivery, which the catalogue does not hold"
    return None


def _ask_llm(question: str, rows: list[dict], feedback: str | None):
    from assistant.llm_client import call_llm

    user = f"Catalogue rows:\n\n{_format_rows(rows)}\n\nCustomer question: {question}"
    if feedback:
        user += (
            f"\n\nYour previous reply was rejected: {feedback}. "
            "Cite only parts from the rows above, as [PART_NUMBER]."
        )
    user += "\n\nRespond ONLY with valid JSON. No markdown."
    result = call_llm(SYSTEM_PROMPT, user, max_tokens=600)
    cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", result.text.strip())
    try:
        data = json.loads(cleaned)
    except json.JSONDecodeError:
        data = {"status": "invalid", "answer": "", "cited_parts": []}
    if not isinstance(data, dict) or not isinstance(data.get("cited_parts", []), list):
        data = {"status": "invalid", "answer": "", "cited_parts": []}
    return data, result


def answer(question: str, already_clarified: bool = False) -> Reply:
    """already_clarified: True when the customer is replying to our one
    clarifying question. If it is still ambiguous, we hand off."""
    start = time.perf_counter()
    reply = _answer(question, already_clarified)
    reply.latency_s = round(time.perf_counter() - start, 2)
    if reply.status == "handoff":
        log_handoff(question, reply.candidates, reply.reason)
        reply.text = HANDOFF_MESSAGE
    return reply


def _answer(question: str, already_clarified: bool) -> Reply:
    topic = needs_human(question)
    found = find_parts(question)
    candidates = [r["part_number"] for r in found.rows]
    if topic:
        if found.mode == "hybrid":  # loose matches are noise for an order or refund query
            candidates = []
        return Reply(
            "handoff",
            "",
            reason=f"needs a person: {topic}",
            search_mode=found.mode,
            candidates=candidates,
        )
    if found.mode == "none" or not found.rows:
        return Reply(
            "handoff",
            "",
            reason="no matching product in the catalogue",
            search_mode=found.mode,
        )
    if found.unmatched_codes:  # any unknown code, even next to a known one
        return Reply(
            "handoff",
            "",
            reason=f"part code {', '.join(found.unmatched_codes)} is not in the catalogue",
            search_mode=found.mode,
            candidates=candidates,
        )
    if found.mode == "hybrid":
        if max(r.get("dense_score", 0.0) for r in found.rows) < DENSE_MIN:
            return Reply(
                "handoff",
                "",
                reason="no catalogue row scored above threshold",
                search_mode=found.mode,
                candidates=candidates,
            )

    rows = found.rows
    feedback = None
    p_tok = c_tok = 0
    for _attempt in range(2):  # first try plus one retry
        try:
            data, result = _ask_llm(question, rows, feedback)
        except Exception as exc:  # quota, network, timeout: a person answers instead
            return Reply("handoff", "", reason=f"LLM error: {type(exc).__name__}: {str(exc)[:120]}",
                         search_mode=found.mode, candidates=candidates)
        p_tok += result.prompt_tokens
        c_tok += result.completion_tokens
        status = data.get("status")
        text = (data.get("answer") or "").strip()
        cited = [str(c) for c in data.get("cited_parts") or []]
        base = dict(
            search_mode=found.mode,
            candidates=candidates,
            prompt_tokens=p_tok,
            completion_tokens=c_tok,
        )
        if status == "handoff":
            return Reply(
                "handoff",
                "",
                reason="model: " + (data.get("reason") or "rows do not answer it"),
                **base,
            )
        if status == "clarify":
            if already_clarified:
                return Reply(
                    "handoff",
                    "",
                    reason="still ambiguous after one clarifying question",
                    **base,
                )
            return Reply("clarify", text, reason=data.get("reason", ""), **base)
        if status == "answer":
            problem = check_answer(text, cited, rows)
            if problem is None:
                keep = {normalise(c) for c in cited}
                cited_rows = [r for r in rows if normalise(r["part_number"]) in keep]
                return Reply(
                    "answer",
                    text,
                    cited=cited_rows,
                    reason=data.get("reason", ""),
                    **base,
                )
            feedback = problem
        else:
            feedback = "reply was not valid JSON with a status"
    return Reply(
        "handoff",
        "",
        reason=f"answer failed the citation check twice ({feedback})",
        **base,
    )


if __name__ == "__main__":
    q = " ".join(sys.argv[1:]) or "I need a cartridge for an Adora Serene basin tap"
    r = answer(q)
    print(json.dumps({k: v for k, v in asdict(r).items() if k != "cited"}, indent=2))
    for row in r.cited:
        print(f"  [{row['part_number']}] {row['name']}  {row['url']}")
