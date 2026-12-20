"use strict";

const KST_FMT = new Intl.DateTimeFormat("ko-KR", {
  timeZone: "Asia/Seoul", year: "numeric", month: "2-digit", day: "2-digit",
  weekday: "short", hour: "2-digit", minute: "2-digit", hourCycle: "h23",
});

async function loadJSON(path) {
  try {
    const res = await fetch(path, { cache: "no-cache" });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    return await res.json();
  } catch (err) {
    console.warn("load failed:", path, err);
    return null;
  }
}

// KST pieces of a timestamp: date "2026.11.30", day "2026.11.30 (월)", time "07:12".
function kst(iso) {
  if (!iso) return null;
  const d = new Date(iso);
  if (isNaN(d)) return null;
  const p = {};
  for (const { type, value } of KST_FMT.formatToParts(d)) p[type] = value;
  const date = `${p.year}.${p.month}.${p.day}`;
  return { date, day: `${date} (${p.weekday})`, time: `${p.hour}:${p.minute}` };
}

function escapeHTML(s) {
  return String(s ?? "").replace(/[&<>"']/g, (c) => (
    { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]
  ));
}

function el(tag, cls, html) {
  const node = document.createElement(tag);
  if (cls) node.className = cls;
  if (html != null) node.innerHTML = html;
  return node;
}

// --- search -----------------------------------------------------------------
// No backend/embeddings on a static site, so "의미 검색" is approximated with
// bilingual synonym expansion + relevance ranking: a Korean query still matches
// English article text (예측 -> prediction/forecast), and related terms co-match.
const SYNONYMS = [
  ["예측", "예보", "prediction", "predict", "predictive", "forecast", "forecasting"],
  ["모델", "모델링", "model", "modeling", "models"],
  ["학습", "훈련", "training", "train", "파인튜닝", "finetuning", "fine-tuning"],
  ["에이전트", "agent", "agents", "agentic"],
  ["데이터", "데이터셋", "data", "dataset", "datasets"],
  ["통계", "통계학", "statistics", "stats", "statistical"],
  ["라이브러리", "패키지", "library", "libraries", "package", "packages"],
  ["프레임워크", "framework", "frameworks"],
  ["검색", "search", "retrieval", "rag", "리트리벌"],
  ["분석", "애널리틱스", "analytics", "analysis"],
  ["시계열", "timeseries", "time-series"],
  ["특성", "피처", "특성공학", "feature", "features", "feature-engineering"],
  ["자바", "java", "jvm", "코틀린", "kotlin"],
  ["스프링", "spring", "springboot", "부트", "boot"],
  ["코틀린", "kotlin", "kmp", "multiplatform"],
  ["노드", "nodejs", "node.js", "node", "npm"],
  // No bare "go": matching is substring-based, so it would expand google / django /
  // mongodb / algorithm into Go queries.
  ["고랭", "golang"],
  ["러스트", "rust", "cargo", "crate", "crates"],
  ["타입스크립트", "typescript", "ts", "tsc", "타입"],
  ["파이썬", "python"],
  ["아키텍처", "architecture", "설계", "design"],
  ["보안", "security", "취약점", "vulnerability", "cve"],
  ["성능", "performance", "throughput", "latency"],
  ["엘엘엠", "llm", "llms", "언어모델", "language-model", "gpt", "claude", "gemini", "라마", "llama", "grok"],
  ["임베딩", "embedding", "embeddings", "벡터", "vector"],
  ["배포", "deployment", "deploy", "mlops", "프로덕션", "production"],
  ["분류", "classification", "classifier", "회귀", "regression"],
];

function tokenize(s) {
  return (String(s || "").toLowerCase().match(/[a-z0-9]+|[가-힣]+/g) || []).filter((t) => t.length >= 2);
}

// Expand a query token to related terms: exact group membership plus substring
// overlap so Korean compounds ("예측모델") reach their parts (예측 + 모델).
function expandTerm(token) {
  const out = new Set([token]);
  for (const group of SYNONYMS) {
    if (group.some((g) => token.includes(g) || g.includes(token))) group.forEach((t) => out.add(t));
  }
  return out;
}

// AND across query tokens; a token is satisfied if it (or a synonym) appears in
// text. Returns a relevance score for ranking, or match=false to filter out.
function searchMatch(query, text) {
  const tokens = tokenize(query);
  if (!tokens.length) return { match: true, score: 0 };
  const t = String(text || "").toLowerCase();
  let score = 0;
  for (const tok of tokens) {
    let hit = false;
    for (const term of expandTerm(tok)) if (t.includes(term)) { hit = true; score++; }
    if (!hit) return { match: false, score: 0 };
  }
  return { match: true, score };
}

// --- bookmarks (내 보관함) ------------------------------------------------------
// Kept in this browser's localStorage, keyed by article URL so the same story
// saved from the digest, the news list or the archive is one bookmark.
const BM_KEY = "lesserpanda_bookmarks_v1";
const BM_PATH =
  "M4 2.5A1.5 1.5 0 0 1 5.5 1h5A1.5 1.5 0 0 1 12 2.5v11.8a.4.4 0 0 1-.64.32L8 12.1l-3.36 2.52a.4.4 0 0 1-.64-.32V2.5Z";
const BM_ICON =
  `<svg class="icon" viewBox="0 0 16 16" stroke="currentColor" stroke-width="1.4" aria-hidden="true"><path d="${BM_PATH}"/></svg>`;

function loadBookmarks() {
  try {
    const list = JSON.parse(localStorage.getItem(BM_KEY) || "[]");
    return Array.isArray(list) ? list.filter((b) => b && b.url) : [];
  } catch {
    return [];
  }
}

let bookmarks = loadBookmarks();
const bmInfo = new Map(); // url -> {url, title, category, source} for every rendered entry

function saveBookmarks() {
  try { localStorage.setItem(BM_KEY, JSON.stringify(bookmarks)); } catch { /* private mode: keep in memory */ }
}

function isSaved(url) {
  return bookmarks.some((b) => b.url === url);
}

function bmButton(rec) {
  if (!rec.url) return "";
  bmInfo.set(rec.url, rec);
  const saved = isSaved(rec.url);
  return (
    `<button type="button" class="bm-btn" data-bm="${escapeHTML(rec.url)}" ` +
    `aria-pressed="${saved}" aria-label="${saved ? "보관 해제" : "기사 보관하기"}">${BM_ICON}</button>`
  );
}

// Every change starts from what is stored now, so a save in another open tab is
// not overwritten by this tab's older copy.
function updateBookmarks(change) {
  bookmarks = loadBookmarks();
  change();
  saveBookmarks();
  syncBookmarks();
}

function toggleBookmark(url) {
  updateBookmarks(() => {
    if (isSaved(url)) {
      bookmarks = bookmarks.filter((b) => b.url !== url);
    } else if (bmInfo.has(url)) {
      bookmarks.unshift({ ...bmInfo.get(url), savedAt: new Date().toISOString() });
    }
  });
}

// Another tab changed the bookmarks: show them here too.
window.addEventListener("storage", (e) => {
  if (e.key !== BM_KEY && e.key !== null) return;
  bookmarks = loadBookmarks();
  syncBookmarks();
});

function syncBookmarks() {
  const saved = new Set(bookmarks.map((b) => b.url));
  for (const btn of document.querySelectorAll(".bm-btn")) {
    const on = saved.has(btn.dataset.bm);
    btn.setAttribute("aria-pressed", String(on));
    btn.setAttribute("aria-label", on ? "보관 해제" : "기사 보관하기");
  }
  const n = bookmarks.length;
  for (const c of document.querySelectorAll("[data-bm-count]")) {
    c.textContent = c.dataset.bmCount === "paren" ? `(${n})` : String(n);
  }
  document.getElementById("bookmarks-note").textContent = `${n}건 · 최근 보관순`;

  const list = document.getElementById("bookmarks-list");
  const empty = document.getElementById("bookmarks-empty");
  list.hidden = !n;
  empty.hidden = !!n;
  list.innerHTML = bookmarks
    .map((b) => {
      const saved = kst(b.savedAt);
      return (
        `<article class="entry">` +
        entryMeta([
          b.category && catTag(b.category),
          b.source && `<span>${escapeHTML(b.source)}</span>`,
          saved && `<span class="mono">보관 ${saved.date} ${saved.time} KST</span>`,
        ]) +
        `<h3 class="entry-title"><a href="${escapeHTML(b.url)}" target="_blank" rel="noopener">${escapeHTML(b.title)}</a></h3>` +
        `<div class="entry-actions">` +
        `<a href="${escapeHTML(b.url)}" target="_blank" rel="noopener">원문 열기</a>` +
        `<button type="button" class="text-btn" data-bm-remove="${escapeHTML(b.url)}">보관 해제</button>` +
        `</div></article>`
      );
    })
    .join("");
}

document.addEventListener("click", (e) => {
  const btn = e.target.closest(".bm-btn");
  if (btn) { toggleBookmark(btn.dataset.bm); return; }
  const remove = e.target.closest("[data-bm-remove]");
  if (remove) {
    const url = remove.dataset.bmRemove;
    updateBookmarks(() => { bookmarks = bookmarks.filter((b) => b.url !== url); });
  }
});

// --- entries ------------------------------------------------------------------
const CHEVRON =
  `<svg class="chevron" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.75" aria-hidden="true">` +
  `<path d="M4 6l4 4 4-4" stroke-linecap="round" stroke-linejoin="round"/></svg>`;

// Category label with its colour dot. "Spring 보안" (a saved advisory) takes Spring's colour.
function catTag(category) {
  const key = String(category).split(" ")[0];
  return `<span class="entry-cat cat-${escapeHTML(key)}">${escapeHTML(category)}</span>`;
}

// Meta line "Category · Source · date"; falsy parts are dropped.
function entryMeta(parts) {
  const shown = parts.filter(Boolean);
  if (!shown.length) return "";
  return `<div class="entry-meta">${shown.join(`<span aria-hidden="true">·</span>`)}</div>`;
}

// A detail is written as two or three paragraphs split by a blank line; older days are one.
function detailParagraphs(detail) {
  return detail
    .split(/\n\s*\n/)
    .map((p) => p.trim())
    .filter(Boolean)
    .map((p) => `<p>${escapeHTML(p)}</p>`)
    .join("");
}

// One article row shared by every list: meta line, linked title, bookmark toggle,
// optional summary and a collapsible detail.
function entry({ tag = "li", lead = false, meta, title, link, summary, detail, bm }) {
  const node = el(tag, "entry" + (lead ? " entry-lead" : ""));
  node.innerHTML =
    `<div class="entry-row"><div class="entry-main">` +
    entryMeta(meta) +
    `<h3 class="entry-title"><a href="${escapeHTML(link)}" target="_blank" rel="noopener">${escapeHTML(title)}</a></h3>` +
    `</div>` +
    bmButton({ url: link, title, ...bm }) +
    `</div>` +
    (summary ? `<p class="entry-summary">${escapeHTML(summary)}</p>` : "") +
    (detail
      ? `<details class="entry-detail"><summary><span>자세히</span>${CHEVRON}</summary>` +
        `<div class="entry-detail-body">${detailParagraphs(detail)}</div></details>`
      : "");
  return node;
}

// One digest highlight. dateLabel (optional) tags the day it ran — used by archive search.
function digestItem(h, { dateLabel, lead } = {}) {
  return entry({
    lead,
    meta: [
      catTag(h.category),
      h.source && `<span>${escapeHTML(h.source)}</span>`,
      dateLabel && `<span class="code">${escapeHTML(dateLabel)}</span>`,
    ],
    title: h.title,
    link: h.link,
    summary: h.summary || h.note || "",
    detail: h.detail,
    bm: { category: h.category, source: h.source },
  });
}

function digestList(highlights, opts) {
  const ul = el("ul", "entry-list");
  for (const h of highlights || []) ul.appendChild(digestItem(h, opts));
  return ul;
}

function renderDigest(data) {
  const section = document.getElementById("digest");
  const body = document.getElementById("digest-body");
  const highlights = (data && data.highlights) || [];
  if (!data || (!data.summary && !highlights.length)) {
    section.hidden = true; // hide until a digest exists
    return;
  }
  const updated = kst(data.updated);
  if (updated) {
    document.getElementById("digest-date").textContent = `${updated.day} · KST`;
    document.getElementById("digest-updated").textContent = `다이제스트 갱신 ${updated.time} KST`;
  }
  if (data.summary) body.appendChild(el("p", "digest-summary", escapeHTML(data.summary)));
  if (highlights.length) body.appendChild(digestList(highlights, { lead: true }));
}

// When the routine last ran (data/digest-status.json.checked_at). A stale value
// means the routine stopped running, so the date shows whenever it is not the digest's day.
function renderLastRun(status, digest) {
  const ran = kst(status && status.checked_at);
  if (!ran) return;
  const digestDay = kst(digest && digest.updated);
  const when = digestDay && digestDay.date === ran.date ? ran.time : `${ran.date} ${ran.time}`;
  const note =
    status.result === "no-new-items" ? " (새 항목 없음)" :
    status.result === "already-today" ? " (오늘 이미 갱신됨)" : "";
  document.getElementById("last-run").textContent = `마지막 실행 ${when} KST${note}`;
}

// One archived day, as a collapsible accordion (browse mode, no query).
function archiveItem(d) {
  const det = el("details", "archive-day");
  const n = (d.highlights || []).length;
  const day = kst(d.date);
  const summary = el("summary");
  summary.innerHTML =
    `<span class="archive-day-head">` +
    `<span class="archive-date mono">${escapeHTML(day ? day.day : d.date || "")}</span>` +
    (d.summary ? `<span class="archive-summary">${escapeHTML(d.summary)}</span>` : "") +
    `</span>` +
    `<span class="archive-count mono">${n}건</span>`;
  det.appendChild(summary);
  det.appendChild(digestList(d.highlights));
  return det;
}

const ARCHIVE_PAGE = 10;      // archived days per "더 보기" step
const ARCHIVE_HITS_PAGE = 20; // archive search hits per step

function renderArchive(data) {
  const wrap = document.getElementById("archive-list");
  const note = document.getElementById("archive-search-note");
  const input = document.getElementById("archive-search");
  const digests = (data && data.digests) || [];
  if (!digests.length) {
    wrap.appendChild(el("p", "empty", "아직 보관된 다이제스트가 없습니다. 매일 갱신되면 이전 다이제스트가 여기 쌓입니다."));
    return;
  }
  document.getElementById("nav-n-archive").textContent = digests.length;
  // Flat index of every archived article, so a search returns matching ARTICLES
  // (not whole days). Each entry carries its own searchable text and the day it ran.
  const articles = [];
  for (const d of digests) {
    for (const h of d.highlights || []) {
      articles.push({ h, date: d.date, text: [d.date, h.category, h.source, h.title, h.summary, h.detail].filter(Boolean).join(" ") });
    }
  }

  const setNote = (txt) => {
    if (!note) return;
    if (txt) { note.hidden = false; note.textContent = txt; } else { note.hidden = true; }
  };

  const dedupe = (list) => {
    const seen = new Set();
    const out = [];
    for (const a of list) {
      const key = a.h.link || a.h.title;
      if (seen.has(key)) continue;
      seen.add(key);
      out.push(a);
    }
    return out;
  };

  let limit = ARCHIVE_PAGE;

  function showBrowse() {
    wrap.innerHTML = "";
    setNote("");
    const days = el("div", "archive-days");
    for (const d of digests.slice(0, limit)) days.appendChild(archiveItem(d));
    wrap.appendChild(days);
    if (digests.length > limit) {
      wrap.appendChild(moreButton(digests.length - limit, () => { limit += ARCHIVE_PAGE; showBrowse(); }, "일"));
    }
  }

  function search(q) {
    const ranked = articles
      .map((a) => ({ a, r: searchMatch(q, a.text) }))
      .filter((o) => o.r.match)
      .sort((x, y) => y.r.score - x.r.score)
      .map((o) => o.a);
    const hits = dedupe(ranked);
    wrap.innerHTML = "";
    setNote(`"${q}" 검색 결과 ${hits.length}건`);
    if (!hits.length) {
      wrap.appendChild(el("p", "empty", "검색 결과가 없습니다. 다른 키워드로 시도해 보세요."));
      return;
    }
    const ul = el("ul", "entry-list");
    for (const a of hits.slice(0, limit)) {
      const day = kst(a.date);
      ul.appendChild(digestItem(a.h, { dateLabel: day ? day.date : a.date }));
    }
    wrap.appendChild(ul);
    if (hits.length > limit) {
      wrap.appendChild(moreButton(hits.length - limit, () => { limit += ARCHIVE_HITS_PAGE; search(q); }));
    }
  }

  function run() {
    const q = ((input && input.value) || "").trim();
    limit = q ? ARCHIVE_HITS_PAGE : ARCHIVE_PAGE;
    if (!q) showBrowse(); else search(q);
  }

  if (input) input.addEventListener("input", run);
  showBrowse();
}

// Category / ecosystem filter chips. counts(label) is read on every refresh, so a
// chip never promises rows the list won't show.
function filterChips(bar, labels, onPick) {
  bar.innerHTML = "";
  const buttons = labels.map((label, i) => {
    const btn = el("button", "filter" + (i === 0 ? " on" : ""));
    btn.type = "button";
    btn.setAttribute("aria-pressed", String(i === 0));
    btn.innerHTML = `${escapeHTML(label)}<span class="filter-n"></span>`;
    btn.addEventListener("click", () => {
      buttons.forEach((b, j) => {
        b.classList.toggle("on", j === i);
        b.setAttribute("aria-pressed", String(j === i));
      });
      onPick(label);
    });
    bar.appendChild(btn);
    return btn;
  });
  return {
    setCounts(countOf) {
      buttons.forEach((b, i) => { b.querySelector(".filter-n").textContent = countOf(labels[i]); });
    },
  };
}

function moreButton(remaining, onClick, unit = "건") {
  const more = el("button", "more", `더 보기 (${remaining}${unit} 남음)`);
  more.type = "button";
  more.addEventListener("click", onClick);
  return more;
}

const NEWS_PAGE = 24; // rows per "더 보기" step — rendering all 1,000+ at once is wasteful

function newsCard(it) {
  const pub = kst(it.published);
  return entry({
    tag: "article",
    meta: [
      catTag(it.category),
      `<span>${escapeHTML(it.source)}</span>`,
      // Many feeds publish a date only (midnight UTC), so a time would be invented.
      pub && `<time class="code">${pub.date}</time>`,
    ],
    title: it.title,
    link: it.link,
    summary: it.summary,
    bm: { category: it.category, source: it.source },
  });
}

function renderNews(data) {
  const list = document.getElementById("news-list");
  const items = (data && data.items) || [];
  if (!items.length) {
    list.appendChild(el("p", "empty", "뉴스를 불러오지 못했습니다. 잠시 후 다시 시도하세요."));
    return;
  }

  const counts = { "전체": items.length };
  for (const i of items) counts[i.category] = (counts[i.category] || 0) + 1;
  const categories = ["전체", ...new Set(items.map((i) => i.category))];
  document.getElementById("news-note").textContent = `총 ${items.length}건 · ${categories.length - 1}개 카테고리`;
  document.getElementById("nav-n-news").textContent = items.length;

  let active = "전체";
  let query = "";
  let limit = NEWS_PAGE;
  const searchInput = document.getElementById("news-search");

  function draw() {
    const shown = items.filter(
      (i) =>
        (active === "전체" || i.category === active) &&
        searchMatch(query, `${i.title} ${i.summary || ""} ${i.source} ${i.category}`).match
    );
    list.innerHTML = "";
    if (!shown.length) {
      list.appendChild(el("p", "empty", "검색 결과가 없습니다. 검색어를 지우거나 다른 카테고리를 골라 보세요."));
      return;
    }
    const rows = el("div", "entry-list");
    for (const it of shown.slice(0, limit)) rows.appendChild(newsCard(it));
    list.appendChild(rows);
    if (shown.length > limit) {
      list.appendChild(moreButton(shown.length - limit, () => { limit += NEWS_PAGE; draw(); }));
    }
  }

  if (searchInput) {
    searchInput.addEventListener("input", () => { query = searchInput.value; limit = NEWS_PAGE; draw(); });
  }
  const chips = filterChips(document.getElementById("filters"), categories, (c) => {
    active = c;
    limit = NEWS_PAGE;
    draw();
  });
  chips.setCounts((c) => counts[c]);
  draw();
}

// Official security advisories (data/security.json, kept a year by fetch_news.py);
// the panel shows the last 90 days, filterable by ecosystem and severity.
const SEC_DAYS = 90;
const SEC_PAGE = 20;
const SEC_ECOSYSTEMS = ["Java", "Spring", "Node", "Go", "Python", "Rust"];
// The toggle hides what is rated MEDIUM/LOW; unrated advisories stay, because Node
// releases, Go entries and Oracle patch notices carry no rating yet often fix High CVEs.
const SEC_MINOR = new Set(["MEDIUM", "LOW"]);

function secItem(a) {
  const pub = kst(a.published);
  const sev = a.severity
    ? `<span class="sev sev-${escapeHTML(a.severity.toLowerCase())}">${escapeHTML(a.severity)}</span>`
    : `<span class="sev sev-none">등급 미분류</span>`;
  const id = a.ids && a.ids[0];
  return entry({
    meta: [
      sev,
      id && `<span class="code sec-id">${escapeHTML(id)}</span>`,
      `<span>${escapeHTML(a.ecosystem)} · ${escapeHTML(a.source)}</span>`,
      pub && `<time class="code">${pub.date}</time>`,
    ],
    title: a.title,
    link: a.link,
    bm: { category: `${a.ecosystem} 보안`, source: a.source },
  });
}

function renderSecurity(data) {
  const list = document.getElementById("sec-list");
  const severeBox = document.getElementById("sec-severe");
  const since = Date.now() - SEC_DAYS * 86_400_000;
  const items = ((data && data.items) || []).filter((a) => a.published && new Date(a.published) >= since);
  if (!items.length) {
    list.appendChild(el("p", "empty", "최근 90일 보안 공지를 불러오지 못했습니다."));
    return;
  }
  document.getElementById("nav-n-security").textContent = items.length;
  let active = "전체";
  let limit = SEC_PAGE;

  function draw() {
    const severeOnly = severeBox && severeBox.checked;
    const bySeverity = items.filter((a) => !severeOnly || !SEC_MINOR.has(a.severity));
    // Counts follow the severity toggle so a chip never promises rows it won't show.
    chips.setCounts((t) => (t === "전체" ? bySeverity.length : bySeverity.filter((a) => a.ecosystem === t).length));
    const shown = bySeverity.filter((a) => active === "전체" || a.ecosystem === active);
    list.innerHTML = "";
    if (!shown.length) {
      list.appendChild(el("p", "empty", "조건에 맞는 공지가 없습니다."));
      return;
    }
    const ul = el("ul", "entry-list");
    for (const a of shown.slice(0, limit)) ul.appendChild(secItem(a));
    list.appendChild(ul);
    if (shown.length > limit) {
      list.appendChild(moreButton(shown.length - limit, () => { limit += SEC_PAGE; draw(); }));
    }
  }

  const chips = filterChips(document.getElementById("sec-filters"), ["전체", ...SEC_ECOSYSTEMS], (t) => {
    active = t;
    limit = SEC_PAGE;
    draw();
  });
  if (severeBox) severeBox.addEventListener("change", () => { limit = SEC_PAGE; draw(); });
  draw();
}

// Which RSS sources each category pulls from — generated from FEEDS by fetch_news.py.
function renderSources(data) {
  const wrap = document.getElementById("sources-list");
  const cats = (data && data.categories) || [];
  if (!cats.length) {
    wrap.appendChild(el("p", "empty", "소스 정보를 불러오지 못했습니다."));
    return;
  }
  document.getElementById("sources-note").textContent = `RSS 피드 ${cats.length}개 카테고리`;
  document.getElementById("nav-n-sources").textContent = cats.length;
  for (const c of cats) {
    const block = el("div", "source-cat");
    const sources = c.sources || [];
    block.innerHTML =
      `<h3>${catTag(c.category)}<span class="source-count">${sources.length}</span></h3>` +
      `<ul class="source-links">` +
      sources.map((s) => `<li><a href="${escapeHTML(s.url)}" target="_blank" rel="noopener">${escapeHTML(s.name)}</a></li>`).join("") +
      `</ul>`;
    wrap.appendChild(block);
  }
}

// --- navigation: active section, J/K and "/" shortcuts ------------------------
// Height of whichever bar sticks to the top: the brand bar on desktop, the section
// menu on phones.
function stickyHeight() {
  const mnav = document.querySelector(".mnav");
  const bar = getComputedStyle(mnav).display !== "none" ? mnav : document.querySelector(".topbar");
  return bar.offsetHeight;
}

function initScrollSpy() {
  const links = [...document.querySelectorAll("[data-nav]")];
  const sections = [...new Set(links.map((a) => a.getAttribute("href")))]
    .map((h) => document.querySelector(h))
    .filter(Boolean);
  const mnav = document.querySelector(".mnav");
  let current = null;
  let queued = false;

  function update() {
    queued = false;
    const line = stickyHeight() + 48;
    const visible = sections.filter((s) => !s.hidden);
    let next = visible[0];
    for (const s of visible) if (s.getBoundingClientRect().top <= line) next = s;
    const doc = document.documentElement;
    if (window.innerHeight + window.scrollY >= doc.scrollHeight - 2) next = visible[visible.length - 1];
    if (!next || next === current) return;
    current = next;
    const href = "#" + next.id;
    for (const a of links) {
      const on = a.getAttribute("href") === href;
      a.setAttribute("aria-current", String(on));
      if (on && a.parentElement === mnav) {
        // keep the active item in view in the one-line phone menu
        const left = a.offsetLeft - 16;
        if (left < mnav.scrollLeft || a.offsetLeft + a.offsetWidth > mnav.scrollLeft + mnav.clientWidth) mnav.scrollLeft = left;
      }
    }
  }

  window.addEventListener("scroll", () => {
    if (!queued) { queued = true; requestAnimationFrame(update); }
  }, { passive: true });
  window.addEventListener("resize", update);
  update();
}

// J / K move between articles on screen; "/" jumps to the news search. Matched on
// e.code so the keys still work with a Korean input method active.
function moveEntry(dir) {
  const entries = [...document.querySelectorAll("main .entry")].filter((n) => n.getClientRects().length);
  // Step from the focused article while it is on screen: near the page bottom the
  // next one cannot scroll up to the line, so position alone would pick it again.
  const focused = document.activeElement.closest(".entry");
  const at = focused ? entries.indexOf(focused) : -1;
  const rect = at >= 0 ? focused.getBoundingClientRect() : null;
  let target;
  if (rect && rect.bottom > 0 && rect.top < window.innerHeight) {
    target = entries[at + dir];
  } else {
    const line = stickyHeight() + 24; // where scroll-margin-top parks an entry
    target = dir > 0
      ? entries.find((n) => n.getBoundingClientRect().top > line + 4)
      : entries.findLast((n) => n.getBoundingClientRect().top < line - 4);
  }
  if (!target) return;
  target.scrollIntoView({ block: "start", behavior: "instant" });
  const link = target.querySelector(".entry-title a");
  if (link) link.focus({ preventScroll: true });
}

function initShortcuts() {
  document.addEventListener("keydown", (e) => {
    if (e.ctrlKey || e.metaKey || e.altKey || e.isComposing) return;
    if (e.target.closest("input, textarea, select, [contenteditable]")) {
      if (e.key === "Escape") e.target.blur();
      return;
    }
    if (e.code === "KeyJ" || e.code === "KeyK") {
      e.preventDefault();
      moveEntry(e.code === "KeyJ" ? 1 : -1);
    } else if (e.key === "/" || (e.code === "Slash" && !e.shiftKey)) { // e.key covers layouts where "/" is Shift+7
      e.preventDefault();
      const search = document.getElementById("news-search");
      search.scrollIntoView({ block: "center", behavior: "instant" });
      search.focus({ preventScroll: true });
    }
  });
}

// Light / dark toggle. index.html applies the saved choice before first paint;
// this keeps the button and the browser's theme-color in step with it.
const THEME_KEY = "lesserpanda_theme";

function initThemeToggle() {
  const btn = document.getElementById("theme-btn");
  const meta = document.querySelector('meta[name="theme-color"]');
  const sync = () => {
    const dark = document.documentElement.dataset.theme === "dark";
    btn.setAttribute("aria-pressed", String(dark));
    btn.setAttribute("aria-label", dark ? "라이트 모드로 전환" : "다크 모드로 전환");
    meta.content = dark ? "#151922" : "#F7F8FA";
  };
  btn.addEventListener("click", () => {
    const dark = document.documentElement.dataset.theme !== "dark";
    if (dark) document.documentElement.dataset.theme = "dark";
    else delete document.documentElement.dataset.theme;
    try { localStorage.setItem(THEME_KEY, dark ? "dark" : "light"); } catch { /* keep for this visit only */ }
    sync();
  });
  sync();
}

(async function init() {
  initShortcuts();
  initThemeToggle();
  const [news, digest, archive, status, sources, security] = await Promise.all([
    loadJSON("data/news.json"),
    loadJSON("data/digest.json"),
    loadJSON("data/archive.json"),
    loadJSON("data/digest-status.json"),
    loadJSON("data/sources.json"),
    loadJSON("data/security.json"),
  ]);
  renderDigest(digest);
  renderLastRun(status, digest);
  renderSecurity(security);
  renderNews(news);
  renderArchive(archive);
  renderSources(sources);
  syncBookmarks();
  const updated = kst(news && news.updated);
  if (updated) {
    const text = `뉴스 갱신 ${updated.date.slice(5)} ${updated.time} KST`;
    document.getElementById("updated").textContent = text;
    // phones hide the top-bar copy, so the news section note carries it there
    document.getElementById("news-note").appendChild(el("span", "news-updated", ` · ${escapeHTML(text)}`));
  }
  initScrollSpy();
})();
