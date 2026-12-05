"""Streamlit demo: customer chat plus a team inbox of hand-offs.

Run: streamlit run app.py
"""

import json

import streamlit as st

from assistant.answer import HANDOFF_LOG, answer

st.set_page_config(page_title="Bathroom Spare Parts assistant (demo)", page_icon="🔧")
st.title("Spare-parts assistant (demo)")
# Local demo only. In production the Team inbox would sit behind staff login.
st.caption(
    "Answers only from a sample of public bathroomspareparts.co.uk product pages "
    "collected on 5 Dec 2026. Not live with customers. Prices and details may have "
    "changed since collection."
)

chat_tab, inbox_tab = st.tabs(["Customer chat", "Team inbox"])

if "messages" not in st.session_state:
    st.session_state.messages = []
    st.session_state.awaiting_clarification = None


def show_reply(reply: dict) -> None:
    st.markdown(reply["text"])
    for row in reply.get("cited", []):
        price = f" · £{row['price']}" if row.get("price") else ""
        link = f" · [product page]({row['url']})" if row.get("url") else ""
        st.markdown(f"- **[{row['part_number']}]** {row['name']}{price}{link}")
    if reply["status"] == "handoff":
        st.info(f"Handed to the team. Reason logged: {reply['reason']}")


with chat_tab:
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            if msg["role"] == "user":
                st.markdown(msg["content"])
            else:
                show_reply(msg["content"])

    question = st.chat_input(
        "Ask about a part, eg 'cartridge for an Adora Serene basin tap'"
    )
    if question:
        st.session_state.messages.append({"role": "user", "content": question})
        with st.chat_message("user"):
            st.markdown(question)
        pending = st.session_state.awaiting_clarification
        full_q = (
            f"{pending} (customer's follow-up: {question})" if pending else question
        )
        with st.chat_message("assistant"), st.spinner("Checking the catalogue..."):
            r = answer(full_q, already_clarified=bool(pending))
            reply = {
                "status": r.status,
                "text": r.text,
                "cited": r.cited,
                "reason": r.reason,
            }
            show_reply(reply)
        st.session_state.awaiting_clarification = (
            question if r.status == "clarify" else None
        )
        st.session_state.messages.append({"role": "assistant", "content": reply})

with inbox_tab:
    st.subheader("Questions handed to the team")
    if not HANDOFF_LOG.exists():
        st.write("No hand-offs yet.")
    else:
        records = []
        for line in HANDOFF_LOG.read_text().splitlines():
            try:
                records.append(json.loads(line))
            except json.JSONDecodeError:
                continue  # one bad line should not hide the rest
        for rec in reversed(records):
            with st.container(border=True):
                st.text(rec["question"])  # plain text: customer input is never rendered as markdown
                st.caption(f"{rec['time']} · reason: {rec['reason']}")
                if rec["candidates"]:
                    st.caption("Possible parts: " + ", ".join(rec["candidates"]))
