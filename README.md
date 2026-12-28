# Agentic AI Research Assistant

A small, easy-to-explain agentic AI project: ask a research question and a
LangGraph agent plans searches, gathers web sources and writes a report
with citations.

## How it works

```mermaid
flowchart LR
    Q[Question] --> P[Planner node<br/>3 search queries]
    P --> R[Researcher node<br/>web search tool]
    R --> W[Writer node<br/>cited report]
    W --> O[Report + Sources<br/>downloadable Markdown]
```

1. **Planner** - the Groq LLM splits the question into 3 search queries
   (default queries if no key is available).
2. **Researcher** - runs the free web search tool for each query:
   DuckDuckGo Lite first, Wikipedia API as fallback. No search API key.
   Results are de-duplicated and capped at 8 sources.
3. **Writer** - writes a concise report from the numbered sources only,
   citing claims as `[1]`, `[2]`, ... and appends a Sources list with
   titles and URLs.

Without a Groq key the app still works in **extractive mode**: findings are
quoted search snippets with citations, clearly labelled as such.

## Tech stack

Python, LangGraph, LangChain (`langchain-groq`), Groq
(`openai/gpt-oss-20b` by default), Streamlit UI, FastAPI endpoint,
requests. Tests with pytest, CI with GitHub Actions.

## Run locally

```bash
pip install -r requirements.txt
export GROQ_API_KEY=your_key_here   # optional; or paste it in the sidebar
streamlit run app.py
```

FastAPI version (same agent):

```bash
uvicorn api:app --reload
# POST /research  {"question": "How does FAISS work?"}
# GET  /health
```

## Deploy (Streamlit Community Cloud)

Deploy `app.py` from this repository and set `GROQ_API_KEY` in the app
Secrets (same pattern as the AI Conversational Chatbot). The key is never
committed to the repository. Without the secret, visitors can paste their
own key in the sidebar or use extractive mode.

## Project structure

```text
app.py           Streamlit UI (question, plan, report, download)
agent.py         LangGraph graph: planner -> researcher -> writer
search_tools.py  DuckDuckGo Lite + Wikipedia search tools
llm.py           Groq via LangChain; key from env/secret/sidebar
api.py           FastAPI POST /research and GET /health
test_agent.py    Planner, agent, citations and search parsing tests
```

## Tests

```bash
python -m pytest test_agent.py -q
```

Tests use a fake LLM and fake search, so they need no keys or network.

## Honest limitations

- Search uses free DuckDuckGo Lite/Wikipedia endpoints; results can be
  rate-limited or thin for niche topics.
- The writer sees search snippets, not full page text, so reports are
  short and should be verified against the cited sources.
- Inline citations are produced by the LLM and can occasionally be
  imperfect; the Sources list itself is built deterministically from the
  actual search results.
- No memory between questions and no multi-agent debate - by design, to
  keep the workflow simple and explainable.

##Live demo

https://adityabkamble-agentic-research.streamlit.app/
## Screenshot
![Live app](https://image.thum.io/get/width/900/https://adityabkamble-agentic-research.streamlit.app/)

## Differentiator

Agentic web research: unlike the document-RAG chatbot in this portfolio, this project plans its own searches and gathers live web/arXiv sources before writing.

## Limitations

- The graph is a fixed planner → researcher → writer pipeline with 3 planned queries; there is no reflection/retry loop or follow-up search round.
- The researcher uses search-result snippets rather than fetching and reading full source pages, so citation quality depends on snippet quality.
- Report quality depends on the Groq model and free search backends; no formal evaluation set or citation-accuracy metric is included yet.

## Tests

7 pytest tests in `test_agent.py`, run in CI.
