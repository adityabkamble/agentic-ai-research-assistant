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
