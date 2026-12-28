"""Agentic research workflow built with LangGraph.

Three simple nodes, easy to explain:
  Planner    - split the question into 3 search sub-questions
  Researcher - run the web search tool for each sub-question
  Writer     - write a short report citing sources as [1], [2], ...

The LLM is injected as a callable ``llm(prompt) -> str`` (Groq via
LangChain in the app). With no LLM, the planner uses default
sub-questions and the writer produces an extractive report from the
search snippets, so the demo still works without an API key.
"""

from __future__ import annotations

import re
from typing import List, TypedDict

from langgraph.graph import END, StateGraph

from search_tools import search_web


class ResearchState(TypedDict, total=False):
    question: str
    plan: List[str]
    sources: List[dict]
    report: str


def parse_plan(text, question, limit=3):
    lines = [re.sub(r"^[\d\-\*\.\s]+", "", line).strip()
             for line in (text or "").splitlines()]
    plan = [line for line in lines if len(line) > 8][:limit]
    return plan or [question, f"{question} key facts", f"{question} latest developments"]


def format_sources(sources):
    return "\n".join(f"[{i}] {s['title']} - {s['url']}"
                     for i, s in enumerate(sources, start=1))


def build_graph(llm=None, search_fn=None):
    search = search_fn or search_web

    def planner(state):
        if llm is None:
            return {"plan": parse_plan("", state["question"])}
        prompt = ("Split this research question into exactly 3 short web "
                  "search queries, one per line, no numbering:\n" + state["question"])
        try:
            return {"plan": parse_plan(llm(prompt), state["question"])}
        except Exception:
            return {"plan": parse_plan("", state["question"])}

    def researcher(state):
        seen, sources = set(), []
        for query in state["plan"]:
            for result in search(query, max_results=3):
                if result["url"] not in seen:
                    seen.add(result["url"])
                    sources.append(result)
        return {"sources": sources[:8]}

    def writer(state):
        sources = state.get("sources", [])
        if not sources:
            return {"report": "No sources were found for this question. "
                              "Please try rephrasing it."}
        evidence = "\n".join(
            f"[{i}] {s['title']}\n{s['snippet']}\n{s['url']}"
            for i, s in enumerate(sources, start=1))
        if llm is None:
            body = "\n\n".join(f"{s['snippet']} [{i}]" for i, s in
                                 enumerate(sources, start=1) if s["snippet"])
            report = f"## Findings (extractive, no LLM key)\n\n{body}"
        else:
            prompt = ("Write a concise research report answering the question "
                      "using only the numbered sources below. Cite every claim "
                      "with its source number like [1]. Use headings: Summary, "
                      "Key findings, Conclusion. Never invent sources.\n\n"
                      f"Question: {state['question']}\n\nSources:\n{evidence}")
            try:
                report = llm(prompt).strip()
            except Exception:
                report = "## Findings\n\n" + "\n\n".join(
                    f"{s['snippet']} [{i}]" for i, s in
                    enumerate(sources, start=1) if s["snippet"])
        return {"report": report + "\n\n## Sources\n" + format_sources(sources)}

    graph = StateGraph(ResearchState)
    graph.add_node("planner", planner)
    graph.add_node("researcher", researcher)
    graph.add_node("writer", writer)
    graph.set_entry_point("planner")
    graph.add_edge("planner", "researcher")
    graph.add_edge("researcher", "writer")
    graph.add_edge("writer", END)
    return graph.compile()


def run_research(question, llm=None, search_fn=None):
    question = (question or "").strip()
    if not question:
        raise ValueError("question must not be empty")
    return build_graph(llm, search_fn).invoke({"question": question})

# --- Quality layer: retries + citation validation ---
from quality import with_retries, validate_citations
_orig_run_research = run_research
def run_research(question, llm=None, search_fn=None):  # noqa: F811
    wrapped_llm = (lambda prompt: with_retries(lambda: llm(prompt), attempts=3)) if callable(llm) else llm
    base_search = search_fn or search_web
    wrapped_search = lambda q, max_results=3: with_retries(lambda: base_search(q, max_results=max_results), attempts=3)
    result = _orig_run_research(question, wrapped_llm, wrapped_search)
    cleaned, report = validate_citations(result.get('report', ''), result.get('sources', []))
    result['report'] = cleaned
    result['citation_report'] = report
    return result
