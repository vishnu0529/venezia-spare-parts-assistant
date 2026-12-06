"""Streamlit demo: customer chat, team inbox of hand-offs, and the catalogue.

Run: streamlit run app.py
Local demo only. In production the Team inbox would sit behind staff login.
"""

import html
import json
from collections import Counter
from datetime import datetime

import streamlit as st

from assistant.answer import HANDOFF_LOG, answer
from assistant.ingest import load_rows

st.set_page_config(
    page_title="Parts assistant (demo)",
    page_icon="🔧",
    layout="wide",
    initial_sidebar_state="expanded",
)

EXAMPLES = [
    "I need a cartridge for my Adora Serene basin tap",
    "Geberit flush plate in black chrome",
    "Do you have part 240.638.00.1?",
    "Which Geberit flush valve fits a Kappa UP200 cistern?",
    "Bath screen seal for 8mm glass",
    "Where is my order 448812?",
]

CSS = """
<style>
.block-container {padding-top: 1.6rem; max-width: 1150px;}
.hero {background: linear-gradient(120deg, #0f2a44 0%, #16507a 100%); color: #fff;
       border-radius: 14px; padding: 22px 26px; margin-bottom: 18px;}
.hero h1 {color: #fff; font-size: 1.7rem; margin: 0 0 4px 0; padding: 0;}
.hero p {color: #d6e4f0; margin: 0; font-size: 0.97rem;}
.pill {display: inline-block; background: rgba(255,255,255,0.14); color: #fff;
       border-radius: 999px; padding: 2px 10px; font-size: 0.78rem; margin-right: 6px;}
.status {display: inline-block; border-radius: 6px; padding: 2px 9px; font-size: 0.78rem;
         font-weight: 600; margin-bottom: 6px;}
.status.answer {background: #e3f4ea; color: #19663a;}
.status.clarify {background: #fff4dc; color: #8a5a00;}
.status.handoff {background: #e8eefc; color: #234a9c;}
.part {border: 1px solid #dfe6ee; border-radius: 10px; padding: 12px 14px; margin: 8px 0;
       background: #fbfcfe;}
.part .code {font-family: ui-monospace, Menlo, monospace; background: #0f2a44; color: #fff;
             border-radius: 5px; padding: 1px 7px; font-size: 0.82rem;}
.part .name {font-weight: 600; margin-left: 6px;}
.part .meta {color: #5b6b7b; font-size: 0.84rem; margin-top: 4px;}
.part .price {float: right; font-weight: 700; color: #0f2a44;}
.part a {font-size: 0.84rem;}
.ticket {border-left: 4px solid #16507a; background: #f6f8fb; border-radius: 6px;
         padding: 10px 14px; margin: 8px 0;}
.ticket .q {font-weight: 600; white-space: pre-wrap;}
.ticket .meta {color: #5b6b7b; font-size: 0.82rem; margin-top: 3px;}
.small {color: #5b6b7b; font-size: 0.85rem;}
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)


@st.cache_resource(show_spinner="Loading the product list...")
def ensure_index() -> int:
    """Build the search index on first start if it is empty (e.g. on Streamlit Cloud,
    where qdrant_data/ is not in the repo). Local runs that already ran ingest skip this."""
    from assistant import vector_store
    from assistant.config import QDRANT_COLLECTION
    from assistant.ingest import ingest

    count = vector_store.get_client().count(collection_name=QDRANT_COLLECTION).count
    return count if count else ingest()


ensure_index()


@st.cache_data
def catalogue() -> list[dict]:
    return load_rows()


def read_handoffs() -> list[dict]:
    if not HANDOFF_LOG.exists():
        return []
    records = []
    for line in HANDOFF_LOG.read_text().splitlines():
        try:
            records.append(json.loads(line))
        except json.JSONDecodeError:
            continue  # one bad line should not hide the rest
    return records


def nice_time(stamp: str) -> str:
    try:
        return datetime.fromisoformat(stamp).strftime("%d %b %Y, %H:%M UTC")
    except ValueError:
        return stamp


def esc(text: str) -> str:
    return html.escape(str(text or ""))


def part_card(row: dict) -> str:
    price = (
        f'<span class="price">£{esc(row["price"])}</span>' if row.get("price") else ""
    )
    link = (
        f'<a href="{esc(row["url"])}" target="_blank">View product page ↗</a>'
        if row.get("url")
        else ""
    )
    fits = (
        f" · Fits: {esc(row['compatible_with'])}" if row.get("compatible_with") else ""
    )
    return (
        f'<div class="part">{price}<span class="code">{esc(row["part_number"])}</span>'
        f'<span class="name">{esc(row["name"])}</span>'
        f'<div class="meta">{esc(row["brand"])} · {esc(row["category"])}{fits}</div>'
        f"{link}</div>"
    )


STATUS_LABEL = {
    "answer": "Answered from the catalogue",
    "clarify": "One quick question",
    "handoff": "Passed to our parts team",
}


def show_reply(reply: dict) -> None:
    status = reply["status"]
    st.markdown(
        f'<span class="status {status}">{STATUS_LABEL[status]}</span>',
        unsafe_allow_html=True,
    )
    st.markdown(esc(reply["text"]).replace("\n", "<br>"), unsafe_allow_html=True)
    if reply.get("cited"):
        st.markdown(
            "".join(part_card(r) for r in reply["cited"]), unsafe_allow_html=True
        )
    if status == "handoff":
        st.markdown(
            '<div class="small">A technical adviser will reply. '
            "Nothing was guessed.</div>",
            unsafe_allow_html=True,
        )


def ask(question: str) -> None:
    pending = st.session_state.awaiting_clarification
    full_q = f"{pending} (customer's follow-up: {question})" if pending else question
    r = answer(full_q, already_clarified=bool(pending))
    st.session_state.messages.append({"role": "user", "content": question})
    st.session_state.messages.append(
        {
            "role": "assistant",
            "content": {
                "status": r.status,
                "text": r.text,
                "cited": r.cited,
                "reason": r.reason,
                "latency": r.latency_s,
            },
        }
    )
    st.session_state.awaiting_clarification = full_q if r.status == "clarify" else None


if "messages" not in st.session_state:
    st.session_state.messages = []
    st.session_state.awaiting_clarification = None

rows = catalogue()
handoffs = read_handoffs()

# ---------- Sidebar ----------
with st.sidebar:
    st.markdown("### How it works")
    st.markdown(
        "1. **Part number first.** Codes like `MB1023` or `240.638.00.1` are matched "
        "exactly, however they are typed.\n"
        "2. **Then by meaning.** Descriptions are matched with hybrid search "
        "(embeddings plus keywords).\n"
        "3. **Cited or handed off.** Every answer names the parts it used. "
        "If it is not sure, a person takes over."
    )
    st.divider()
    st.markdown("### Catalogue in this demo")
    c1, c2 = st.columns(2)
    c1.metric("Products", len(rows))
    c2.metric("Brands", len({r["brand"] for r in rows}))
    for cat, n in Counter(r["category"] for r in rows).most_common():
        st.markdown(f'<div class="small">{esc(cat)}: {n}</div>', unsafe_allow_html=True)
    st.divider()
    if st.button("Start a new conversation", width="stretch"):
        st.session_state.messages = []
        st.session_state.awaiting_clarification = None
        st.rerun()
    st.markdown(
        '<div class="small">Sample of public bathroomspareparts.co.uk product pages, '
        "collected 5 Dec 2026. Prices may have changed. Not live with customers.</div>",
        unsafe_allow_html=True,
    )

# ---------- Header ----------
st.markdown(
    '<div class="hero"><h1>Spare-parts assistant</h1>'
    "<p>Find the right bathroom spare part by part number or description. "
    "Every answer is taken from the product list and cited.</p>"
    '<div style="margin-top:10px"><span class="pill">Demo</span>'
    f'<span class="pill">{len(rows)} products</span>'
    '<span class="pill">Hands off when unsure</span></div></div>',
    unsafe_allow_html=True,
)

chat_tab, inbox_tab, cat_tab = st.tabs(
    ["💬  Customer chat", f"📥  Team inbox ({len(handoffs)})", "📦  Catalogue"]
)

# ---------- Customer chat ----------
with chat_tab:
    if not st.session_state.messages:
        st.markdown("#### What part are you looking for?")
        st.markdown(
            '<div class="small">Try one of these, or type your own below.</div>',
            unsafe_allow_html=True,
        )
        cols = st.columns(3)
        for i, ex in enumerate(EXAMPLES):
            if cols[i % 3].button(ex, key=f"ex{i}", width="stretch"):
                with st.spinner("Checking the catalogue..."):
                    ask(ex)
                st.rerun()

    for msg in st.session_state.messages:
        with st.chat_message(
            msg["role"], avatar="🙂" if msg["role"] == "user" else "🔧"
        ):
            if msg["role"] == "user":
                st.markdown(esc(msg["content"]), unsafe_allow_html=True)
            else:
                show_reply(msg["content"])

    if st.session_state.awaiting_clarification:
        st.info("Reply to the question above so we can pick the right part.")

placeholder = (
    "Your answer..."
    if st.session_state.awaiting_clarification
    else "Ask about a part, eg 'cartridge for an Adora Serene basin tap' or 'MB1023'"
)
question = st.chat_input(placeholder)
if question:
    with chat_tab, st.spinner("Checking the catalogue..."):
        ask(question)
    st.rerun()

# ---------- Team inbox ----------
with inbox_tab:
    st.markdown("#### Questions handed to the team")
    st.markdown(
        '<div class="small">Each hand-off is logged with the reason and any '
        "candidate parts, so an adviser starts from a shortlist. "
        "In production this view would sit behind staff login.</div>",
        unsafe_allow_html=True,
    )
    if not handoffs:
        st.write("No hand-offs yet.")
    else:

        def reason_group(reason: str) -> str:
            if reason.startswith("needs a person:"):
                return reason.split(":", 1)[1].strip().capitalize()
            if "not in the catalogue" in reason or "threshold" in reason:
                return "Not in the catalogue"
            if "ambiguous" in reason:
                return "Still ambiguous"
            return "Could not answer safely"

        groups = Counter(reason_group(h["reason"]) for h in handoffs)
        mcols = st.columns(min(4, len(groups) + 1))
        mcols[0].metric("Total", len(handoffs))
        for col, (g, n) in zip(mcols[1:], groups.most_common(3), strict=False):
            col.metric(g, n)
        choice = st.selectbox("Filter by reason", ["All"] + sorted(groups))
        for h in reversed(handoffs):
            if choice != "All" and reason_group(h["reason"]) != choice:
                continue
            cands = ", ".join(h.get("candidates") or []) or "none"
            st.markdown(
                f'<div class="ticket"><div class="q">{esc(h["question"])}</div>'
                f'<div class="meta">{esc(nice_time(h["time"]))} · {esc(h["reason"])}</div>'
                f'<div class="meta">Possible parts: {esc(cands)}</div></div>',
                unsafe_allow_html=True,
            )

# ---------- Catalogue ----------
with cat_tab:
    st.markdown("#### Products the assistant can answer from")
    q = st.text_input("Filter", placeholder="Brand, part number or words in the name")
    shown = [
        r
        for r in rows
        if not q
        or q.lower()
        in " ".join([r["part_number"], r["brand"], r["name"], r["category"]]).lower()
    ]
    st.dataframe(
        [
            {
                "Part number": r["part_number"],
                "Brand": r["brand"],
                "Name": r["name"],
                "Category": r["category"],
                "Price (£)": r["price"],
                "Link": r["url"],
            }
            for r in shown
        ],
        column_config={
            "Link": st.column_config.LinkColumn("Link", display_text="Open")
        },
        hide_index=True,
        width="stretch",
    )
    st.caption(f"{len(shown)} of {len(rows)} products")
