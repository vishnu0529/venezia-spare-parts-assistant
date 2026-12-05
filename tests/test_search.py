"""Behaviour tests that need no LLM key and no vector index.

The catalogue rows are a small fixture so the tests do not depend on the
collected sample.
"""

import json
from types import SimpleNamespace

import pytest

from assistant import answer as answer_mod
from assistant import search as search_mod
from assistant import vector_store

ROWS = (
    {
        "part_number": "MB1129",
        "brand": "Adora",
        "name": "Adora 28mm Basin Tap Cartridge MB1129",
        "category": "Tap cartridges",
        "description": "Basin Diameter 28mm Total Length 51mm",
        "compatible_with": "",
        "price": "11.67",
        "url": "https://example.test/mb1129",
    },
    {
        "part_number": "MB1039-01",
        "brand": "Adora",
        "name": "Adora Aqua Clockwise Close Basin Cartridge MB1039-01",
        "category": "Tap cartridges",
        "description": "",
        "compatible_with": "",
        "price": "12.50",
        "url": "https://example.test/mb1039-01",
    },
    {
        "part_number": "MB1039-02",
        "brand": "Adora",
        "name": "Adora Aqua Anti-Clockwise Close Basin Cartridge MB1039-02",
        "category": "Tap cartridges",
        "description": "",
        "compatible_with": "",
        "price": "12.50",
        "url": "https://example.test/mb1039-02",
    },
)


@pytest.fixture(autouse=True)
def fixture_catalogue(monkeypatch, tmp_path):
    monkeypatch.setattr(search_mod, "_rows", lambda: ROWS)
    monkeypatch.setattr(answer_mod, "HANDOFF_LOG", tmp_path / "handoffs.jsonl")

    def weak_hybrid(query, top_k=5):
        return [dict(ROWS[0], chunk_id="x", score=0.01, dense_score=0.40)]

    monkeypatch.setattr(vector_store, "search", weak_hybrid)
    return tmp_path


def _fake_llm(payloads):
    calls = []

    def fake(question, rows, feedback):
        calls.append(feedback)
        data = payloads[min(len(calls) - 1, len(payloads) - 1)]
        return data, SimpleNamespace(prompt_tokens=10, completion_tokens=5)

    return fake, calls


@pytest.mark.parametrize("query", ["MB1129", "mb 1129", "Do you sell part mb-1129?"])
def test_part_number_exact_hit(query):
    result = search_mod.find_parts(query)
    assert result.mode == "exact"
    assert [r["part_number"] for r in result.rows] == ["MB1129"]


def test_partial_code_returns_both_variants():
    result = search_mod.find_parts("cartridge MB1039")
    assert result.mode == "prefix"
    assert {r["part_number"] for r in result.rows} == {"MB1039-01", "MB1039-02"}


def test_unknown_part_number_hands_off(monkeypatch, fixture_catalogue):
    fake, calls = _fake_llm([{"status": "answer", "answer": "x", "cited_parts": []}])
    monkeypatch.setattr(answer_mod, "_ask_llm", fake)
    reply = answer_mod.answer("Have you got part ZX99887 in chrome?")
    assert reply.status == "handoff"
    assert "ZX99887" in reply.reason
    assert calls == []  # never reached the LLM
    log = (fixture_catalogue / "handoffs.jsonl").read_text().splitlines()
    record = json.loads(log[-1])
    assert set(record) == {"time", "question", "candidates", "reason"}


def test_no_citation_retries_once_then_hands_off(monkeypatch):
    fake, calls = _fake_llm(
        [{"status": "answer", "answer": "Yes, that cartridge fits.", "cited_parts": []}]
    )
    monkeypatch.setattr(answer_mod, "_ask_llm", fake)
    reply = answer_mod.answer("What is MB1129?")
    assert reply.status == "handoff"
    assert len(calls) == 2  # first try plus exactly one retry
    assert "citation" in reply.reason


def test_cited_answer_passes():
    text = "That is the [MB1129] Adora 28mm Basin Tap Cartridge MB1129, £11.67."
    assert answer_mod.check_answer(text, ["MB1129"], [ROWS[0]]) is None


def test_invented_price_or_code_is_rejected():
    rows = [ROWS[0]]
    assert "9.99" in answer_mod.check_answer(
        "[MB1129] Adora cartridge, £9.99", ["MB1129"], rows
    )
    assert "MB2000" in answer_mod.check_answer(
        "[MB1129] Adora cartridge, also try MB2000", ["MB1129"], rows
    )


def test_human_topics_hand_off_without_llm(monkeypatch):
    fake, calls = _fake_llm([{"status": "answer"}])
    monkeypatch.setattr(answer_mod, "_ask_llm", fake)
    for q in [
        "How do I fit MB1129 to my combi boiler?",
        "Where is my order 12345?",
        "I want a refund for MB1129",
    ]:
        assert answer_mod.answer(q).status == "handoff"
    assert calls == []


def test_part_word_before_number_is_not_an_invented_code():
    # Eval run 1 item 8: "part 98127000" was joined into "Part98127000".
    text = "Yes, part [MB1129] is the Adora 28mm Basin Tap Cartridge MB1129."
    assert answer_mod.check_answer(text, ["MB1129"], [ROWS[0]]) is None


def test_review_fixes_grounding():
    rows = [ROWS[1]]
    # A code cut down from a real one is not accepted.
    assert answer_mod.check_answer(
        "[MB1039-01] Adora cartridge, also MB103", ["MB1039-01"], rows
    )
    # Stock or delivery claims are rejected: the catalogue holds neither.
    assert answer_mod.check_answer(
        "[MB1039-01] Adora cartridge is in stock", ["MB1039-01"], rows
    )
    # A bracketed code that is not cited is rejected.
    assert answer_mod.check_answer(
        "[MB1039-01] or [ZZ1] Adora cartridge", ["MB1039-01"], rows
    )


def test_unknown_code_next_to_known_code_hands_off(monkeypatch):
    fake, calls = _fake_llm([{"status": "answer"}])
    monkeypatch.setattr(answer_mod, "_ask_llm", fake)
    reply = answer_mod.answer("price of ZZ9999X and MB1129")
    assert reply.status == "handoff" and "ZZ9999X" in reply.reason
    assert calls == []
