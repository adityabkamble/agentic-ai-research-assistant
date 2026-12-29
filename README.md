# Agentic AI Research Assistant

Ask a research question and a LangGraph agent plans searches, gathers web sources, validates citations and writes a cited report with Markdown/PDF download.

## Live demo
https://adityabkamble-agentic-research.streamlit.app/

![Live app](https://image.thum.io/get/width/900/https://adityabkamble-agentic-research.streamlit.app/)

## How it works
1. **Planner** — Groq LLM splits the question into 3 search queries (defaults if no key).
2. **Researcher** — DuckDuckGo Lite first, Wikipedia fallback, arXiv for academic topics; results de-duplicated and capped at 8 sources, with retries.
3. **Writer** — concise report from numbered sources only, citing claims as [1], [2], …
4. **Citation check** — validates citations against the source list, removes invalid ones and shows valid/invalid/source counts (live-verified 2026-12-29: 8 valid, 0 invalid removed, 8 sources).

Without a Groq key the app still works in clearly labelled extractive mode using quoted search snippets with citations.

## Tech stack
Python, LangGraph, LangChain (`langchain-groq`), Groq (`openai/gpt-oss-20b` by default), Streamlit UI, FastAPI endpoint, requests, pytest, GitHub Actions CI.

## Run locally
```bash
pip install -r requirements.txt
export GROQ_API_KEY=your_key_here   # optional; or paste it in the sidebar
streamlit run app.py
```
FastAPI version:
```bash
uvicorn api:app --reload
# POST /research {"question": "How does FAISS work?"}
# GET /health
```

## Deploy
Streamlit Community Cloud: deploy `app.py` and set `GROQ_API_KEY` in app Secrets. The key is never committed. Without it, visitors can paste their own key in the sidebar or use extractive mode.

## Project structure
```text
app.py           Streamlit UI
agent.py         LangGraph planner -> researcher -> writer
search_tools.py  DuckDuckGo Lite, Wikipedia and arXiv search tools
quality.py       Citation validation and PDF generation
llm.py           Groq via LangChain
api.py           FastAPI POST /research and GET /health
test_agent.py    9 pytest tests
```

## Tests
9 pytest tests in `test_agent.py` covering planning, agent flow, citation/source handling, search parsing, arXiv, retries and PDF generation. Run in CI.

## Limitations
Free search sources can rate-limit or return thin results; reports are only as good as the retrieved sources. This is a small, explainable agent pipeline, not a production research system.
