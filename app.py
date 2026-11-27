"""Step 8 — A simple screen: a question box that answers from the SOPs.

    streamlit run app.py
"""
import os

import streamlit as st

from rag.answer import IDK, MODEL, answer
from rag.store import get_collection

st.set_page_config(page_title="NorthStar SOP Assistant", page_icon="📄")
st.title("NorthStar SOP Assistant")
st.caption("Ask about late deliveries, refunds, reassignments, safety or customer updates. "
           "Answers come only from the SOP PDFs, with the page they came from.")


@st.cache_resource  # open the database once, not on every click
def load_collection():
    return get_collection()


try:
    collection = load_collection()
except RuntimeError as e:
    st.error(f"{e}")
    st.stop()

if not os.getenv("ANTHROPIC_API_KEY"):
    st.error("ANTHROPIC_API_KEY is not set. Copy .env.example to .env and paste your key.")
    st.stop()

with st.sidebar:
    k = st.slider("Pieces to retrieve", 1, 8, 4, help="How many chunks are sent to the model.")
    st.caption(f"Model: {MODEL}  \nChunks in index: {collection.count()}")
    st.markdown("**Try:**\n- Who has to approve a full refund?\n- How much credit does a Silver "
                "customer get for an SLA breach?\n- What should a technician do during lightning?")

with st.form("ask"):
    question = st.text_input("Your question", placeholder="e.g. How many times can a job be reassigned?")
    submitted = st.form_submit_button("Ask")

if submitted and question.strip():
    with st.spinner("Searching the SOPs..."):
        result = answer(question, k=k, collection=collection)

    if result["answer"].startswith(IDK):
        st.warning(result["answer"])
    else:
        st.success(result["answer"])

    with st.expander("What the model was given (retrieved pieces)"):
        for h in result["sources"]:
            st.markdown(f"**{h['source']}**, page {h['page']} · distance {h['distance']:.3f}")
            st.text(h["text"])
