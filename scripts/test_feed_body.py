#!/usr/bin/env python3
"""Unit tests for feed_body.py: the article body a feed carries, for a page that answers 403.

Run: python scripts/test_feed_body.py   (plain asserts, no network)
"""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))  # feed_body imports fetch_news as a sibling
_spec = importlib.util.spec_from_file_location("feed_body", Path(__file__).with_name("feed_body.py"))
fb = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(fb)

LINK = "https://medium.com/daangn/event-bus-56851bab985a?source=rss----4505f82a2dbd---4"
ITEMS = [{"link": LINK, "source": "Daangn Tech"},
         {"link": "https://news.example/a", "source": "No Such Feed"}]
ARTICLE = "<h3>Event Bus</h3><p>하루 160억 건&amp;실시간</p><ul><li>Kafka</li><li>Flink</li></ul>" + "<p>본문</p>" * 400


def feed(*entries):
    """Stand-in for read_feed that records which feed URLs were read."""
    urls = []

    def read(url):
        urls.append(url)
        return list(entries)
    return read, urls


def raises(link, items, read):
    try:
        fb.body(link, items, read)
    except fb.NoBody as exc:
        return str(exc)
    raise AssertionError("expected NoBody")


def test_to_text_keeps_blocks_apart():
    text = fb.to_text("<h3>제목</h3><p>첫 &amp; 문단<br/>둘째 줄</p>\n\n<li>항목</li>")
    assert text == "제목\n첫 & 문단\n둘째 줄\n항목", text


def test_entry_body_prefers_full_content_over_summary():
    entry = {"summary": "<p>짧은 소개</p>", "content": [{"value": ARTICLE}]}
    assert fb.entry_body(entry).startswith("Event Bus\n하루 160억 건&실시간\nKafka\nFlink")


def test_find_entry_ignores_a_changed_tracking_query():
    entries = [{"link": "https://medium.com/daangn/other"},
               {"link": "https://medium.com/daangn/event-bus-56851bab985a?source=rss----other"}]
    assert fb.find_entry(entries, LINK) is entries[1]
    assert fb.find_entry(entries[:1], LINK) is None


def test_find_entry_keeps_the_query_that_names_the_item():
    entries = [{"link": "https://news.ycombinator.com/item?id=2"}]
    assert fb.find_entry(entries, "https://news.ycombinator.com/item?id=1") is None
    assert fb.find_entry(entries, "https://news.ycombinator.com/item?id=2&utm_source=x") is entries[0]


def test_a_failing_feed_does_not_hide_the_sources_other_feeds():
    items = [{"link": "https://news.ycombinator.com/item?id=1", "source": "Hacker News"}]
    urls = []

    def read(url):
        urls.append(url)
        if len(urls) == 1:
            raise OSError("502")
        return [{"link": items[0]["link"], "summary": ARTICLE}]
    assert fb.body(items[0]["link"], items, read).startswith("Event Bus")
    assert len(urls) == 2, urls

    def down(_url):
        raise OSError("timed out")
    assert "could not be read: timed out" in raises(items[0]["link"], items, down)


def test_body_reads_the_feed_of_the_items_source():
    read, urls = feed({"link": LINK, "summary": "소개", "content": [{"value": ARTICLE}]})
    assert fb.body(LINK, ITEMS, read).startswith("Event Bus")
    assert urls == ["https://medium.com/feed/daangn"], urls


def test_teaser_is_not_a_body():
    read, _ = feed({"link": LINK, "summary": "<p>요약 한 줄</p>"})
    assert "only a teaser" in raises(LINK, ITEMS, read)


def test_unknown_link_and_missing_entry():
    read, urls = feed()
    assert "not a link" in raises("https://elsewhere.example/x", ITEMS, read)
    assert "no feed" in raises("https://news.example/a", ITEMS, read)
    assert urls == []
    assert "no longer lists" in raises(LINK, ITEMS, read)


if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for t in tests:
        t()
    print(f"all {len(tests)} feed_body tests passed")
