"""Find catalogue rows for a customer question.

Order:
1. Part-number lookup. Any token that looks like a part code is normalised
   (case, spaces, dashes, dots stripped) and matched exactly against the
   catalogue. An exact hit means we answer from that row only.
2. Prefix and model-code lookup (name, fits or description). "MB1039" can match MB1039-01 and MB1039-02
   (ambiguous, so answer.py asks which one). A code that appears in a row's
   name or "fits" field (a tap or valve model) also counts.
3. Hybrid search (dense + BM25, fused with RRF) for descriptive questions.
"""

import re
from dataclasses import dataclass, field
from functools import lru_cache

from assistant.ingest import load_rows

_CODE_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9\-./]*[A-Za-z0-9]")
_UNIT_RE = re.compile(r"^\d+(?:[.\-/]\d+)*(mm|cm|m|bar|l|in|inch|kg|g|v|w|kw)$", re.I)


def normalise(code: str) -> str:
    return re.sub(r"[^A-Z0-9]", "", code.upper())


def looks_like_code(token: str) -> bool:
    norm = normalise(token)
    if len(norm) < 4 or _UNIT_RE.match(token):
        return False
    has_digit = any(c.isdigit() for c in norm)
    has_alpha = any(c.isalpha() for c in norm)
    if has_digit and has_alpha:
        return True
    # Digit-only codes (eg Geberit 242.044.11.1) need some length or punctuation.
    return has_digit and (len(norm) >= 6 or bool(re.search(r"[\-.]", token)))


def code_tokens(query: str, join_pairs: bool = True) -> list[str]:
    tokens = _CODE_RE.findall(query)
    codes = [t for t in tokens if looks_like_code(t)]
    if not join_pairs:
        return codes
    # "MB 1129" typed with a space: try adjacent pairs too.
    for a, b in zip(tokens, tokens[1:], strict=False):
        if (
            a.isalpha()
            and len(a) <= 4
            and b.isdigit()
            and looks_like_code(a + b)
        ):
            codes.append(a + b)
    return codes


@lru_cache(maxsize=1)
def _rows() -> tuple[dict, ...]:
    return tuple(load_rows())


def reload_rows() -> None:
    _rows.cache_clear()


@dataclass
class SearchResult:
    mode: str  # exact | prefix | model_code | hybrid | none
    rows: list[dict] = field(default_factory=list)
    codes: list[str] = field(default_factory=list)  # code-like tokens in query
    unmatched_codes: list[str] = field(default_factory=list)


def lookup_codes(query: str) -> SearchResult:
    codes = code_tokens(query)
    direct = {t for t in _CODE_RE.findall(query) if looks_like_code(t)}
    rows = _rows()
    exact, prefix, model, unmatched = [], [], [], []
    for code in codes:
        norm = normalise(code)
        hit = [r for r in rows if normalise(r["part_number"]) == norm]
        if hit:
            exact.extend(hit)
            continue
        pre = [
            r
            for r in rows
            if len(norm) >= 5 and normalise(r["part_number"]).startswith(norm)
        ]
        if pre:
            prefix.extend(pre)
            continue
        mod = [
            r
            for r in rows
            if norm in normalise(r["compatible_with"])
            or norm in normalise(r["name"])
            or norm in normalise(r["description"])
        ]
        if mod:
            model.extend(mod)
            continue
        if code in direct:  # a joined pair like "size 15" is only a guess
            unmatched.append(code)

    def dedupe(items: list[dict]) -> list[dict]:
        seen, out = set(), []
        for r in items:
            if r["part_number"] not in seen:
                seen.add(r["part_number"])
                out.append(r)
        return out

    for mode, found in (("exact", exact), ("prefix", prefix), ("model_code", model)):
        if found:
            return SearchResult(mode, dedupe(found), codes, unmatched)
    return SearchResult("none", [], codes, unmatched)


def find_parts(query: str, top_k: int = 5) -> SearchResult:
    result = lookup_codes(query)
    if result.rows:
        return result
    from assistant import vector_store

    hits = vector_store.search(query, top_k=top_k)
    return SearchResult("hybrid", hits, result.codes, result.unmatched_codes)
