"""Free web search tools - no API key needed.

Engines are tried in order until one returns results: DuckDuckGo HTML,
DuckDuckGo Lite, Bing, then the Wikipedia search API with keywords only.
Each result is a dict with title, url and snippet; the agent numbers
them so the final report can cite sources as [1], [2], ...
"""

from __future__ import annotations

import html
import re
from urllib.parse import parse_qs, unquote, urlparse

import requests

HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; agentic-ai-research-assistant/1.0)"}
STOP = {"what", "is", "the", "a", "an", "how", "does", "do", "are", "between",
        "difference", "key", "facts", "latest", "developments", "best",
        "practices", "for", "of", "and", "vs", "versus"}


def _clean(text):
    return html.unescape(re.sub(r"<[^>]+>", "", text or "")).strip()


def _real_url(href):
    href = html.unescape(href or "")
    if "uddg=" in href:
        return unquote(parse_qs(urlparse(href).query).get("uddg", [href])[0])
    return href


def keyword_query(query):
    words = [w for w in re.findall(r"[A-Za-z0-9]+", query.lower()) if w not in STOP]
    return " ".join(words) or query


def parse_ddg_lite(page, max_results=3):
    links = re.findall(r'<a[^>]+class=["\']result-link["\'][^>]+href=["\']([^"\']+)["\'][^>]*>(.*?)</a>', page, re.S)
    snippets = re.findall(r'class=["\']result-snippet["\'][^>]*>(.*?)</td>', page, re.S)
    results = []
    for i, (href, title) in enumerate(links[:max_results]):
        results.append({"title": _clean(title), "url": _real_url(href),
                        "snippet": _clean(snippets[i]) if i < len(snippets) else ""})
    return [r for r in results if r["url"].startswith("http")]


def parse_ddg_html(page, max_results=3):
    links = re.findall(r'<a[^>]+class=["\']result__a["\'][^>]+href=["\']([^"\']+)["\'][^>]*>(.*?)</a>', page, re.S)
    snippets = re.findall(r'class=["\']result__snippet["\'][^>]*>(.*?)</a>', page, re.S)
    results = []
    for i, (href, title) in enumerate(links[:max_results]):
        results.append({"title": _clean(title), "url": _real_url(href),
                        "snippet": _clean(snippets[i]) if i < len(snippets) else ""})
    return [r for r in results if r["url"].startswith("http")]


def parse_bing(page, max_results=3):
    blocks = re.findall(r'<li class="b_algo".*?</li>', page, re.S)
    results = []
    for block in blocks[:max_results]:
        link = re.search(r'<h2[^>]*><a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', block, re.S)
        snippet = re.search(r'<p[^>]*>(.*?)</p>', block, re.S)
        if link:
            results.append({"title": _clean(link.group(2)), "url": _real_url(link.group(1)),
                            "snippet": _clean(snippet.group(1)) if snippet else ""})
    return [r for r in results if r["url"].startswith("http")]


def search_wikipedia(query, max_results=3, session=None):
    get = (session or requests).get
    response = get("https://en.wikipedia.org/w/api.php",
                   params={"action": "query", "list": "search",
                           "srsearch": keyword_query(query),
                           "format": "json", "srlimit": max_results},
                   headers=HEADERS, timeout=10)
    response.raise_for_status()
    return [{"title": item["title"],
             "url": "https://en.wikipedia.org/wiki/" + item["title"].replace(" ", "_"),
             "snippet": _clean(item.get("snippet", ""))}
            for item in response.json()["query"]["search"]]


ENGINES = [
    ("https://html.duckduckgo.com/html/", "q", parse_ddg_html),
    ("https://lite.duckduckgo.com/lite/", "q", parse_ddg_lite),
    ("https://www.bing.com/search", "q", parse_bing),
]


def search_web(query, max_results=3, session=None):
    """Search the web; return [] instead of raising on network errors."""
    get = (session or requests).get
    for url, param, parser in ENGINES:
        try:
            response = get(url, params={param: query}, headers=HEADERS, timeout=10)
            response.raise_for_status()
            results = parser(response.text, max_results)
            if results:
                return results
        except Exception:
            continue
    try:
        return search_wikipedia(query, max_results, session)
    except Exception:
        return []

def parse_mojeek(page, max_results=3):
    links = re.findall(r'<a[^>]+class=["\']title["\'][^>]+href=["\']([^"\']+)["\'][^>]*>(.*?)</a>', page, re.S)
    snippets = re.findall(r'<p class=["\']s["\'][^>]*>(.*?)</p>', page, re.S)
    results = []
    for i, (href, title) in enumerate(links[:max_results]):
        results.append({"title": _clean(title), "url": _real_url(href),
                        "snippet": _clean(snippets[i]) if i < len(snippets) else ""})
    return [r for r in results if r["url"].startswith("http")]


ENGINES.insert(0, ("https://www.mojeek.com/search", "q", parse_mojeek))

# --- Free API sources (no key): GitHub, arXiv, Hacker News ---
# General web engines are often blocked from cloud IPs, so these APIs
# provide relevant technical sources for topics like LangGraph.

def _get_json(url, params, session=None):
    response = (session or requests).get(url, params=params, headers=HEADERS, timeout=10)
    response.raise_for_status()
    return response.json()


def search_github(query, max_results=3, session=None):
    data = _get_json("https://api.github.com/search/repositories",
                     {"q": keyword_query(query), "sort": "stars", "per_page": max_results}, session)
    return [{"title": item["full_name"], "url": item["html_url"],
             "snippet": (item.get("description") or "") + f" (GitHub repository, {item.get('stargazers_count', 0)} stars)"}
            for item in data.get("items", [])[:max_results]]


def parse_arxiv(feed, max_results=3):
    entries = re.findall(r"<entry>(.*?)</entry>", feed, re.S)
    results = []
    for entry in entries[:max_results]:
        title = re.search(r"<title>(.*?)</title>", entry, re.S)
        link = re.search(r"<id>(.*?)</id>", entry, re.S)
        summary = re.search(r"<summary>(.*?)</summary>", entry, re.S)
        if title and link:
            results.append({"title": _clean(title.group(1)), "url": _clean(link.group(1)),
                            "snippet": _clean(summary.group(1))[:400] if summary else ""})
    return results


def search_arxiv(query, max_results=3, session=None):
    response = (session or requests).get(
        "https://export.arxiv.org/api/query",
        params={"search_query": "all:" + keyword_query(query), "max_results": max_results},
        headers=HEADERS, timeout=10)
    response.raise_for_status()
    return parse_arxiv(response.text, max_results)


def search_hacker_news(query, max_results=3, session=None):
    data = _get_json("https://hn.algolia.com/api/v1/search",
                     {"query": keyword_query(query), "tags": "story", "hitsPerPage": max_results}, session)
    return [{"title": hit.get("title") or "Hacker News story",
             "url": hit.get("url") or f"https://news.ycombinator.com/item?id={hit.get('objectID')}",
             "snippet": f"Hacker News discussion, {hit.get('points', 0)} points"}
            for hit in data.get("hits", [])[:max_results]]


def _relevance(result, query):
    words = keyword_query(query).split()
    title = result["title"].lower()
    snippet = result["snippet"].lower()
    return sum(3 for w in words if w in title) + sum(1 for w in words if w in snippet)


def search_apis(query, max_results=3, session=None):
    merged, seen = [], set()
    for finder, limit in [(search_github, 2), (search_arxiv, 1),
                          (search_hacker_news, 1), (search_wikipedia, 1)]:
        try:
            for result in finder(query, limit, session):
                if result["url"] not in seen:
                    seen.add(result["url"])
                    merged.append(result)
        except Exception:
            continue
    merged.sort(key=lambda r: _relevance(r, query), reverse=True)
    return merged[:max_results]


_web_search = search_web


def search_web(query, max_results=3, session=None):  # noqa: F811
    """Web engines first; free API sources merged in for relevance."""
    results = _web_search(query, max_results, session)
    if results:
        return results
    return search_apis(query, max_results, session)

def search_web(query, max_results=3, session=None):  # noqa: F811
    """Merge free API sources with web results, ranked by relevance.

    The original web search falls back to Wikipedia alone when engines
    are blocked; API sources (GitHub/arXiv/HN) are more relevant for
    technical topics, so they are always merged in.
    """
    merged, seen = [], set()
    for result in search_apis(query, max_results, session) + _web_search(query, max_results, session):
        if result["url"] not in seen:
            seen.add(result["url"])
            merged.append(result)
    merged.sort(key=lambda r: _relevance(r, query), reverse=True)
    return merged[:max_results]

def search_openalex(query, max_results=3, session=None):
    data = _get_json('https://api.openalex.org/works', {'search': keyword_query(query), 'per-page': max_results}, session)
    return [{'title': w.get('display_name') or 'OpenAlex work', 'url': w.get('doi') or w.get('id'), 'snippet': 'OpenAlex scholarly work, cited by ' + str(w.get('cited_by_count', 0))} for w in data.get('results', [])[:max_results] if w.get('doi') or w.get('id')]


def search_ddg_instant(query, max_results=3, session=None):
    data = _get_json('https://api.duckduckgo.com/', {'q': query, 'format': 'json', 'no_html': 1}, session)
    results = []
    if data.get('AbstractURL'):
        results.append({'title': data.get('Heading') or query, 'url': data['AbstractURL'], 'snippet': data.get('AbstractText', '')})
    for topic in data.get('RelatedTopics', []):
        if topic.get('FirstURL') and len(results) < max_results:
            results.append({'title': topic.get('Text', '')[:80], 'url': topic['FirstURL'], 'snippet': topic.get('Text', '')})
    return results[:max_results]


_orig_search_apis = search_apis


def search_apis(query, max_results=3, session=None):  # noqa: F811
    merged, seen = [], set()
    for finder, limit in [(search_github, 2), (search_ddg_instant, 2), (search_openalex, 1), (search_arxiv, 1), (search_hacker_news, 1), (search_wikipedia, 1)]:
        try:
            for result in finder(query, limit, session):
                if result['url'] not in seen:
                    seen.add(result['url']); merged.append(result)
        except Exception:
            continue
    merged.sort(key=lambda r: _relevance(r, query), reverse=True)
    return merged[:max_results]

def search_searx(query, max_results=3, session=None):
    for base in ['https://searx.be', 'https://search.bus-hit.me', 'https://searx.tiekoetter.com']:
        try:
            data = _get_json(base + '/search', {'q': query, 'format': 'json'}, session)
            results = [{'title': r.get('title', ''), 'url': r.get('url', ''), 'snippet': r.get('content', '')} for r in data.get('results', [])[:max_results] if r.get('url')]
            if results:
                return results
        except Exception:
            continue
    return []


def parse_brave(page, max_results=3):
    links = re.findall(r'<a[^>]+href="(https?://[^"]+)"[^>]*class="[^"]*result-header[^"]*"[^>]*>(.*?)</a>', page, re.S)
    if not links:
        links = re.findall(r'class="[^"]*snippet[^\"]*"[^>]*>.*?<a[^>]+href="(https?://[^"]+)"[^>]*>(.*?)</a>', page, re.S)
    return [{'title': _clean(t), 'url': u, 'snippet': ''} for u, t in links[:max_results]]


def search_brave(query, max_results=3, session=None):
    response = (session or requests).get('https://search.brave.com/search', params={'q': query}, headers=HEADERS, timeout=10)
    response.raise_for_status()
    return parse_brave(response.text, max_results)


_prev_search_apis = search_apis


def search_apis(query, max_results=3, session=None):  # noqa: F811
    merged, seen = [], set()
    for finder, limit in [(search_searx, 3), (search_brave, 2), (search_github, 2), (search_ddg_instant, 1), (search_wikipedia, 1)]:
        try:
            for result in finder(query, limit, session):
                if result['url'] not in seen and _relevance(result, query) > 0:
                    seen.add(result['url']); merged.append(result)
        except Exception:
            continue
    merged.sort(key=lambda r: _relevance(r, query), reverse=True)
    return merged[:max_results] or _prev_search_apis(query, max_results, session)
