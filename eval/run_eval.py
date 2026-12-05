"""Run eval/questions.json against the assistant and write raw results.

Scoring (from CLAUDE.md):
- answerable item: correct if the reply is an answer citing one of the expected parts.
- trap item: correct if the reply is a hand-off (the hand-off text is fixed,
  so it cannot contain invented facts).

Usage: python eval/run_eval.py [label]
Writes eval/results_<label>.json and prints a summary.
"""

import json
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from assistant import answer as answer_mod  # noqa: E402

# Keep eval hand-offs out of the demo's team inbox.
answer_mod.HANDOFF_LOG = ROOT / "eval" / "handoffs_eval.jsonl"


def score(item: dict, reply) -> bool:
    if item["expect"] == "handoff":
        return reply.status == "handoff"
    cited = {c["part_number"].upper() for c in reply.cited}
    return reply.status == "answer" and bool(
        cited & {p.upper() for p in item["expected_parts"]}
    )


def main(label: str) -> None:
    items = json.loads((ROOT / "eval" / "questions.json").read_text())
    results = []
    for item in items:
        reply = answer_mod.answer(item["question"])
        if reply.reason.startswith("LLM error"):
            # Do not let an outage score as a correct trap hand-off.
            sys.exit(f"Stopped at item {item['id']}: {reply.reason}")
        ok = score(item, reply)
        results.append(
            {
                **item,
                "pass": ok,
                "status": reply.status,
                "cited": [c["part_number"] for c in reply.cited],
                "reason": reply.reason,
                "search_mode": reply.search_mode,
                "answer": reply.text,
                "latency_s": reply.latency_s,
                "prompt_tokens": reply.prompt_tokens,
                "completion_tokens": reply.completion_tokens,
            }
        )
        print(
            f"{'PASS' if ok else 'FAIL'} {item['id']:>3} {item['type']:<8} "
            f"{reply.status:<8} {','.join(results[-1]['cited']) or '-':<20} "
            f"{item['question'][:60]}",
            flush=True,
        )
    out = ROOT / "eval" / f"results_{label}.json"
    out.write_text(json.dumps(results, indent=2))

    def tally(kind):
        group = [r for r in results if (r["expect"] == "handoff") == (kind == "trap")]
        return sum(r["pass"] for r in group), len(group)

    a_ok, a_n = tally("answerable")
    t_ok, t_n = tally("trap")
    by_type = {}
    for r in results:
        ok, n = by_type.get(r["type"], (0, 0))
        by_type[r["type"]] = (ok + r["pass"], n + 1)
    lat = [r["latency_s"] for r in results]
    llm = [r for r in results if r["prompt_tokens"]]
    print(f"\nAnswerable: {a_ok}/{a_n}   Traps handed off: {t_ok}/{t_n}")
    print("By type:", {k: f"{v[0]}/{v[1]}" for k, v in by_type.items()})
    print(f"Latency p50: {statistics.median(lat):.2f}s  max: {max(lat):.2f}s")
    if llm:
        print(
            "Tokens per LLM question (mean): "
            f"{statistics.mean(r['prompt_tokens'] for r in llm):.0f} in / "
            f"{statistics.mean(r['completion_tokens'] for r in llm):.0f} out "
            f"({len(llm)} of {len(results)} questions reached the LLM)"
        )
    print("Wrote", out)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "run1")
