"""Streamlit UI for the Agentic AI Research Assistant."""

import streamlit as st

from agent import run_research
from llm import DEFAULT_MODEL, get_llm

st.set_page_config(page_title="Agentic AI Research Assistant", page_icon="🔎")
st.title("🔎 Agentic AI Research Assistant")
st.caption("A LangGraph agent that plans, searches the web and writes a "
           "report with citations: Planner → Researcher → Writer.")

with st.sidebar:
    st.header("Settings")
    user_key = st.text_input("Groq API key (optional)", type="password",
                             help="Leave empty to use the server key if set, "
                                  "or extractive mode without an LLM.")
    model = st.text_input("Groq model", value=DEFAULT_MODEL)
    st.markdown("**How it works**\n1. **Planner** splits your question "
                "into 3 searches.\n2. **Researcher** runs free web search "
                "(DuckDuckGo, Wikipedia fallback).\n3. **Writer** writes a "
                "report citing sources as [1], [2], ...")

try:
    server_key = st.secrets.get("GROQ_API_KEY")
except Exception:
    server_key = None

col1, col2 = st.columns(2)
if col1.button("Example: LangGraph vs LangChain"):
    st.session_state["question"] = "What is the difference between LangGraph and LangChain?"
if col2.button("Example: RAG best practices"):
    st.session_state["question"] = "What are best practices for retrieval augmented generation?"
question = st.text_area("Research question", key="question",
                        placeholder="e.g. How does FAISS vector search work?")

if st.button("Research", type="primary"):
    if not question.strip():
        st.warning("Please enter a research question.")
    else:
        llm = get_llm(user_key or server_key, model)
        with st.spinner("Planning, searching and writing..."):
            result = run_research(question, llm=llm)
        st.session_state["result"] = result
        st.session_state["used_llm"] = llm is not None

result = st.session_state.get("result")
if result:
    if not st.session_state.get("used_llm"):
        st.info("Extractive mode: no Groq key was available, so findings "
                "are quoted search snippets with citations.")
    with st.expander("Agent plan (search queries)", expanded=True):
        for step in result["plan"]:
            st.write("-", step)
    st.markdown(result["report"])
    st.download_button("Download report (Markdown)", result["report"],
                       file_name="research-report.md", mime="text/markdown")
