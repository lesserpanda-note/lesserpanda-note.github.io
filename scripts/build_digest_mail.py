#!/usr/bin/env python3
"""Build the digest mail from data/digest.json.

The cloud routine runs this after it pushes a new digest and sends the result through
its Gmail connector. The mail is the short form: per highlight under a category heading,
its Korean headline, the one- or two-sentence `summary` under it, and the original title
as the link; the long `detail` is left to the site.

  python scripts/build_digest_mail.py [--digest FILE] [--status FILE] [--categories AI,Agents,...]
  python scripts/build_digest_mail.py --empty [--status FILE]

Under the highlights the mail says how many candidates the run chose from and which of them
it could not read, from data/digest-status.json: on 2026-12-25 the mail showed four items
and nothing about the nine candidates left out unread, two of them the day's best.

`--empty` builds the mail of a day with no pick from the status alone: one line with the
candidate count and the unread hosts. On 2026-12-26 the run judged 21 candidates, carried
none and sent nothing, which read the same as a run that never happened.

Prints {"subject", "html", "text", "count"} as JSON. `count` is the number of highlights
in the chosen categories; at 0 there is nothing to send, except with `--empty`, whose
count is always 0. The recipient never appears here: the repo is public, so the address
lives only in the routine's prompt.
"""
from __future__ import annotations

import argparse
import html
import json
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlsplit

SITE_URL = "https://lesserpanda-note.github.io/"
KST = timezone(timedelta(hours=9))
WEEKDAYS = "월화수목금토일"

# CLAUDE.md order, with the site's colors from assets/style.css (.cat-*).
CATEGORY_COLORS = {
    "Java": "#e76f00", "Kotlin": "#6a2ee8", "Spring": "#6db33f", "Node": "#3d7a2f",
    "Go": "#0098bd", "Rust": "#c0392b", "TypeScript": "#1d4ed8", "AI": "#7c3aed",
    "Agents": "#0d9488", "Architecture": "#64748b", "Infra": "#a16207", "AIPlatform": "#7c2d12", "Python": "#3776ab", "DataScience": "#06b6d4",
    "Korea": "#d946ef",
}
CATEGORIES = list(CATEGORY_COLORS)

# A 합쇼체 sentence ends in 다. — the first one is the fallback line when there is no headline.
_FIRST_SENTENCE = re.compile(r"^(.+?다\.)(?:\s|$)", re.S)


def one_line(h: dict) -> str:
    """The highlight's short Korean line: its headline, else the summary's first sentence."""
    headline = (h.get("headline") or "").strip()
    if headline:
        return headline
    summary = (h.get("summary") or "").strip()
    m = _FIRST_SENTENCE.match(summary)
    return m.group(1) if m else summary


def summary_line(h: dict) -> str:
    """The summary shown under the line: all of it, or the rest when the line is its first sentence."""
    summary = (h.get("summary") or "").strip()
    if (h.get("headline") or "").strip():
        return summary
    m = _FIRST_SENTENCE.match(summary)
    return summary[m.end():].strip() if m else ""


def unread_hosts(status: dict) -> tuple[int, str]:
    """(how many candidates went unread, 'medium.com 2건, metr.org 1건'). The routine writes
    `unreadable` by hand, so an entry may be a bare URL or lack its link: the line never
    costs the mail."""
    unreadable = status.get("unreadable")
    if not isinstance(unreadable, list):
        return 0, ""
    hosts: dict[str, int] = {}
    for u in unreadable:
        link = u if isinstance(u, str) else u.get("link", "") if isinstance(u, dict) else ""
        try:
            host = (urlsplit(str(link)).hostname or "").removeprefix("www.")
        except ValueError:  # "http://[bad": counted, not named
            host = ""
        if host:
            hosts[host] = hosts.get(host, 0) + 1
    return len(unreadable), ", ".join(f"{h} {n}건" for h, n in hosts.items())


def selection_line(status: dict | None) -> str:
    """'후보 43건 중 6건을 골랐습니다. 본문을 읽지 못해 뺀 후보가 5건 있습니다(medium.com 2건, …).'
    Empty unless the status is that of a run that wrote a digest."""
    if not status or status.get("result") != "updated" or not status.get("candidates"):
        return ""
    line = f"후보 {status['candidates']}건 중 {status.get('picked', 0)}건을 골랐습니다."
    unread, named = unread_hosts(status)
    if not unread:
        return line
    return line + f" 본문을 읽지 못해 뺀 후보가 {unread}건 있습니다" + (f"({named})." if named else ".")


def empty_line(status: dict) -> str:
    """'후보 21건 중 실을 글이 없었습니다. 본문을 읽지 못한 후보가 2건 있습니다(…).'"""
    if not status.get("candidates"):
        return "새로 수집된 글이 없었습니다."
    line = f"후보 {status['candidates']}건 중 실을 글이 없었습니다."
    unread, named = unread_hosts(status)
    if not unread:
        return line
    return line + f" 본문을 읽지 못한 후보가 {unread}건 있습니다" + (f"({named})." if named else ".")


def date_label(updated: str) -> str:
    """'2026-12-10T03:29:20Z' -> '12월 10일 (목)' in KST."""
    t = datetime.fromisoformat(updated.replace("Z", "+00:00")).astimezone(KST)
    return f"{t.month}월 {t.day}일 ({WEEKDAYS[t.weekday()]})"


def build(digest: dict, categories: list[str] | None = None, status: dict | None = None) -> dict:
    wanted = set(categories or CATEGORIES)
    highlights = digest.get("highlights", [])
    groups = {c: [h for h in highlights if h.get("category") == c] for c in CATEGORIES if c in wanted}
    groups = {c: hs for c, hs in groups.items() if hs}
    count = sum(len(hs) for hs in groups.values())
    others = len(highlights) - count
    day = date_label(digest["updated"])
    subject = f"[lesserpanda-note] {day} 다이제스트 · {count}건"
    lead = " · ".join(groups) + f" · {count}건"
    footer = "자세한 설명은 사이트에서 볼 수 있습니다." if not others else \
        f"자세한 설명과 다른 카테고리 {others}건은 사이트에서 볼 수 있습니다."
    selection = selection_line(status)

    e = html.escape
    sections = []
    text_lines = [f"{day} 다이제스트", lead, ""]
    for cat, hs in groups.items():
        rows = "".join(
            '<tr><td style="padding:0 0 14px">'
            f'<div style="font-size:15px;line-height:1.6;font-weight:600;color:#151922">{e(one_line(h))}</div>'
            + (f'<div style="margin:2px 0 4px;font-size:13px;line-height:1.6;color:#434751">{e(s)}</div>'
               if (s := summary_line(h)) else "")
            + f'<a href="{e(h["link"])}" style="font-size:13px;color:#3155E7;text-decoration:none">{e(h["title"])} ↗</a>'
            "</td></tr>"
            for h in hs)
        sections.append(
            '<tr><td style="padding:18px 0 4px;border-top:1px solid #DFE2EF">'
            f'<div style="font-size:12px;font-weight:700;color:{CATEGORY_COLORS[cat]};letter-spacing:.3px;margin-bottom:10px">● {e(cat)}</div>'
            f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0">{rows}</table>'
            "</td></tr>")
        text_lines.append(f"● {cat}")
        for h in hs:
            text_lines.append(f"- {one_line(h)}")
            if s := summary_line(h):
                text_lines.append(f"  {s}")
            text_lines += [f"  {h['title']}", f"  {h['link']}"]
        text_lines.append("")
    # The URL gets a line of its own: a plain-text client links up to the next space, so
    # "사이트(URL)에서" made ")에서" part of the link.
    text_lines += [*([selection, ""] if selection else []), footer, SITE_URL]

    body = (
        '<div style="background:#F7F8FA;padding:20px 12px;font-family:-apple-system,BlinkMacSystemFont,'
        "'Apple SD Gothic Neo','Malgun Gothic',sans-serif;word-break:keep-all\">"
        '<table role="presentation" width="100%" style="max-width:560px;margin:0 auto;background:#ffffff;'
        'border:1px solid #DFE2EF;border-radius:8px" cellpadding="0" cellspacing="0"><tr><td style="padding:24px 24px 8px">'
        '<div style="font-size:12px;color:#434751">lesserpanda-note</div>'
        f'<div style="margin:4px 0 2px;font-size:20px;font-weight:700;color:#151922">{e(day)} 다이제스트</div>'
        f'<div style="font-size:13px;color:#434751;margin-bottom:12px">{e(lead)}</div>'
        f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0">{"".join(sections)}</table>'
        '<div style="padding:14px 0 10px;border-top:1px solid #DFE2EF;font-size:12px;line-height:1.6;color:#434751">'
        + (f"{e(selection)}<br>" if selection else "")
        + e(footer).replace("사이트", f'<a href="{SITE_URL}" style="color:#3155E7">사이트</a>')
        + "</div></td></tr></table></div>")
    return {"subject": subject, "html": body, "text": "\n".join(text_lines), "count": count}


def build_empty(status: dict) -> dict:
    """The mail of a run that judged the day and carried nothing ("none-qualified",
    "no-new-items"): the day, one line, the site."""
    day = date_label(status["checked_at"])
    line = empty_line(status)
    footer = "지난 다이제스트는 사이트에서 볼 수 있습니다."
    e = html.escape
    body = (
        '<div style="background:#F7F8FA;padding:20px 12px;font-family:-apple-system,BlinkMacSystemFont,'
        "'Apple SD Gothic Neo','Malgun Gothic',sans-serif;word-break:keep-all\">"
        '<table role="presentation" width="100%" style="max-width:560px;margin:0 auto;background:#ffffff;'
        'border:1px solid #DFE2EF;border-radius:8px" cellpadding="0" cellspacing="0"><tr><td style="padding:24px 24px 8px">'
        '<div style="font-size:12px;color:#434751">lesserpanda-note</div>'
        f'<div style="margin:4px 0 12px;font-size:20px;font-weight:700;color:#151922">{e(day)} 다이제스트</div>'
        f'<div style="padding:0 0 14px;font-size:15px;line-height:1.6;color:#151922">{e(line)}</div>'
        '<div style="padding:14px 0 10px;border-top:1px solid #DFE2EF;font-size:12px;line-height:1.6;color:#434751">'
        + e(footer).replace("사이트", f'<a href="{SITE_URL}" style="color:#3155E7">사이트</a>')
        + "</div></td></tr></table></div>")
    return {"subject": f"[lesserpanda-note] {day} 다이제스트 · 실을 글 없음", "html": body,
            "text": "\n".join([f"{day} 다이제스트", "", line, "", footer, SITE_URL]), "count": 0}


def main() -> int:
    p = argparse.ArgumentParser(description="Build the digest mail from data/digest.json.")
    p.add_argument("--digest", type=Path, default=Path(__file__).resolve().parent.parent / "data" / "digest.json")
    p.add_argument("--status", type=Path, default=Path(__file__).resolve().parent.parent / "data" / "digest-status.json")
    p.add_argument("--categories", help="comma-separated; default: all thirteen")
    p.add_argument("--empty", action="store_true",
                   help="the mail of a day with no pick, from the status file alone")
    args = p.parse_args()
    if args.empty:
        status = json.loads(args.status.read_text(encoding="utf-8"))
        if status.get("result") not in ("none-qualified", "no-new-items"):
            p.error(f"--empty is for a run with no pick, not result {status.get('result')!r}")
        json.dump(build_empty(status), sys.stdout, ensure_ascii=False)
        print()
        return 0
    categories = None
    if args.categories:
        categories = [c.strip() for c in args.categories.split(",") if c.strip()]
        unknown = [c for c in categories if c not in CATEGORY_COLORS]
        if unknown:
            p.error(f"unknown categories: {', '.join(unknown)}")
    digest = json.loads(args.digest.read_text(encoding="utf-8"))
    status = json.loads(args.status.read_text(encoding="utf-8")) if args.status.exists() else None
    json.dump(build(digest, categories, status), sys.stdout, ensure_ascii=False)
    print()
    return 0


if __name__ == "__main__":
    sys.exit(main())
