"""Free web search tools - no API key needed.

Primary: DuckDuckGo Lite HTML results. Fallback: Wikipedia search API.
Each result is a dict with title, url and snippet; the agent numbers
them so the final report can cite sources as [1], [2], ...
"""

from __future__ import annotations

import html
import re
from urllib.parse import parse_qs, unquote, urlparse

import requests

HEADERS = {"User-Agent": "agentic-ai-research-assistant/1.0"}


def _clean(text):
    return html.unescape(re.sub(r"<[^>]+>", "", text or "")).strip()


def _real_url(href):
    href = html.unescape(href or "")
    if "uddg=" in href:
        return unquote(parse_qs(urlparse(href).query).get("uddg", [href])[0])
    return href


def parse_ddg_lite(page, max_results=3):
    links = re.findall(r'<a[^>]+class=["\']result-link["\'][^>]+href=["\']([^"\']+)["\'][^>]*>(.*?)</a>', page, re.S)
    snippets = re.findall(r'class=["\']result-snippet["\'][^>]*>(.*?)</td>', page, re.S)
    results = []
    for i, (href, title) in enumerate(links[:max_results]):
        results.append({"title": _clean(title), "url": _real_url(href),
                        "snippet": _clean(snippets[i]) if i < len(snippets) else ""})
    return [r for r in results if r["url"].startswith("http")]


def search_wikipedia(query, max_results=3, session=None):
    get = (session or requests).get
    response = get("https://en.wikipedia.org/w/api.php",
                   params={"action": "query", "list": "search", "srsearch": query,
                           "format": "json", "srlimit": max_results},
                   headers=HEADERS, timeout=10)
    response.raise_for_status()
    return [{"title": item["title"],
             "url": "https://en.wikipedia.org/wiki/" + item["title"].replace(" ", "_"),
             "snippet": _clean(item.get("snippet", ""))}
            for item in response.json()["query"]["search"]]


def search_web(query, max_results=3, session=None):
    """Search the web; return [] instead of raising on network errors."""
    get = (session or requests).get
    try:
        response = get("https://lite.duckduckgo.com/lite/",
                       params={"q": query}, headers=HEADERS, timeout=10)
        response.raise_for_status()
        results = parse_ddg_lite(response.text, max_results)
        if results:
            return results
    except Exception:
        pass
    try:
        return search_wikipedia(query, max_results, session)
    except Exception:
        return []
