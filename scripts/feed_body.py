#!/usr/bin/env python3
"""Print an article's body as its feed carries it, for a page the routine cannot open.

Medium answers 403 to the digest routine's WebFetch, so on 2026-12-24 and 2026-12-25 every
Daangn Tech post was left out as unreadable (an Event Bus write-up on Kafka among them)
while the feed the item came from carried the whole article. Toss Tech, NAVER D2 and
Statistical Modeling publish full bodies in their feeds too.

  python scripts/feed_body.py LINK

LINK is an item's link as data/news.json stores it. The body goes to stdout as plain text.
Exit 1 with the reason on stderr when the link is not a feed item, the feed no longer
lists it, or the feed carries only a teaser.
"""
from __future__ import annotations

import html
import json
import re
import sys
import urllib.request
from collections.abc import Callable, Iterable
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit

import feedparser

import fetch_news

NEWS = Path(__file__).resolve().parent.parent / "data" / "news.json"

# Under this a feed entry is a teaser, not the article: Towards Data Science and Byline
# Network entries measured 154 to 360 characters, full articles 3,000 to 21,000 (2026-12-25).
MIN_BODY_CHARS = 1000

_BLOCK_END_RE = re.compile(r"</(?:p|div|h[1-6]|li|pre|blockquote|figure|tr)>|<br\s*/?>", re.I)
_TAG_RE = re.compile(r"<[^>]+>")
_BLANK_RE = re.compile(r"\s*\n\s*")
_SPACE_RE = re.compile(r"[ \t\xa0]+")


class NoBody(Exception):
    """The feed cannot supply this article's body; the message says why."""


def to_text(raw: str) -> str:
    """HTML to plain text, one line per block element."""
    text = html.unescape(_TAG_RE.sub("", _BLOCK_END_RE.sub("\n", raw)))
    return _BLANK_RE.sub("\n", _SPACE_RE.sub(" ", text)).strip()


def entry_body(entry: dict) -> str:
    """The fullest text an entry has: `content` when the feed sends one, else its summary."""
    parts = [c.get("value") or "" for c in entry.get("content") or []]
    parts += [entry.get("summary") or "", entry.get("description") or ""]
    return to_text(max(parts, key=len))


def _untracked(link: str) -> str:
    """The link without its tracking parameters. The rest of the query stays: it is what
    tells one Hacker News item (`item?id=…`) from another."""
    parts = urlsplit(link)
    query = [(k, v) for k, v in parse_qsl(parts.query, keep_blank_values=True)
             if k != "source" and not k.startswith("utm_")]
    return parts._replace(query=urlencode(query), fragment="").geturl()


def find_entry(entries: Iterable[dict], link: str) -> dict | None:
    """The entry for `link`. Medium appends `?source=rss-…`, which can differ between two
    reads of one feed, so links that match up to their tracking parameters are one article."""
    entries = list(entries)
    for same in (lambda a: a == link, lambda a: _untracked(a) == _untracked(link)):
        for e in entries:
            if same(e.get("link") or ""):
                return e
    return None


def read_feed(url: str) -> list[dict]:
    raw = fetch_news.read_url(urllib.request.Request(url, headers={"User-Agent": fetch_news.USER_AGENT}))
    return feedparser.parse(raw).entries


def body(link: str, items: Iterable[dict], read: Callable[[str], list[dict]] = read_feed) -> str:
    source = next((it["source"] for it in items if it["link"] == link), None)
    if source is None:
        raise NoBody("not a link in data/news.json")
    urls = [url for url, label, _category in fetch_news.FEEDS if label == source]
    if not urls:
        raise NoBody(f"{source} has no feed in FEEDS")
    entry, failed = None, None
    for url in urls:  # a source can have several feeds; one that fails must not hide the others
        try:
            entry = find_entry(read(url), link)
        except OSError as exc:
            failed = exc
            continue
        if entry:
            break
    if entry is None:
        raise NoBody(f"the {source} feed could not be read: {failed}" if failed
                     else f"the {source} feed no longer lists it")
    text = entry_body(entry)
    if len(text) < MIN_BODY_CHARS:
        raise NoBody(f"the {source} feed carries only a teaser ({len(text)} characters)")
    return text


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 1:
        print(__doc__, file=sys.stderr)
        return 2
    items = json.loads(NEWS.read_text(encoding="utf-8"))["items"]
    try:
        print(body(args[0], items))
    except NoBody as exc:
        print(f"no body: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
