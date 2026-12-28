from agent import format_sources, parse_plan, run_research
from search_tools import parse_ddg_lite


def fake_search(query, max_results=3):
    return [{"title": f"Result for {query}", "url": "https://example.com/" + query.replace(" ", "-"),
             "snippet": f"Evidence about {query}."}]


def fake_llm(prompt):
    if "Split this research" in prompt:
        return "alpha topic basics\nbeta topic uses\ngamma topic limits"
    return "## Summary\nFindings are cited [1] and [2]."


def test_plan_parsing_and_fallback():
    assert parse_plan("1. first query here\n- second query here", "q") == [
        "first query here", "second query here"]
    assert len(parse_plan("", "my question")) == 3


def test_agent_with_llm_cites_sources():
    result = run_research("What is X?", llm=fake_llm, search_fn=fake_search)
    assert len(result["plan"]) == 3
    assert len(result["sources"]) == 3
    assert "[1]" in result["report"]
    assert "## Sources" in result["report"]
    assert "https://example.com/alpha-topic-basics" in result["report"]


def test_agent_without_llm_is_extractive():
    result = run_research("What is X?", llm=None, search_fn=fake_search)
    assert "extractive" in result["report"]
    assert "[1]" in result["report"]


def test_no_sources_message():
    result = run_research("obscure", llm=None, search_fn=lambda q, max_results=3: [])
    assert "No sources" in result["report"]


def test_ddg_parsing():
    page = ('<a class="result-link" href="//duckduckgo.com/l/?uddg=https%3A%2F%2Fexample.com%2Fa">Title A</a>'
            '<td class="result-snippet">Snippet <b>A</b></td>')
    assert parse_ddg_lite(page) == [{"title": "Title A", "url": "https://example.com/a",
                                     "snippet": "Snippet A"}]


def test_format_sources():
    assert format_sources([{"title": "T", "url": "https://x"}]) == "[1] T - https://x"

def test_arxiv_parsing_and_relevance():
    from search_tools import _relevance, parse_arxiv
    feed = "<entry><title>LangGraph Agents</title><id>https://arxiv.org/abs/1</id><summary>About langgraph</summary></entry>"
    assert parse_arxiv(feed)[0]["url"] == "https://arxiv.org/abs/1"
    good = {"title": "langchain-ai/langgraph", "snippet": "agent framework"}
    bad = {"title": "Scala", "snippet": "language"}
    assert _relevance(good, "LangGraph vs LangChain") > _relevance(bad, "LangGraph vs LangChain")

from quality import make_pdf, validate_citations, with_retries
def test_retries_and_citation_validation():
    calls = {'n': 0}
    def flaky():
        calls['n'] += 1
        if calls['n'] < 3:
            raise RuntimeError('boom')
        return 'ok'
    assert with_retries(flaky, delay=0) == 'ok'
    cleaned, report = validate_citations('A [1] B [9]', [{'title': 'x'}])
    assert '[9]' not in cleaned and report['invalid'] == [9]
def test_make_pdf():
    assert make_pdf('Title', 'Hello (world)').startswith(b'%PDF')
