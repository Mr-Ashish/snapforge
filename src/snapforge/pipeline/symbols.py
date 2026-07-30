"""Symbol-aware window extraction — land on real methods, not headers/docstrings."""

from __future__ import annotations

import re
from dataclasses import dataclass

# Domain verbs that must NEVER be stop-worded (user intent cores)
INTENT_VERBS = frozenset(
    {
        "create",
        "write",
        "read",
        "unlink",
        "search",
        "browse",
        "dispatch",
        "route",
        "call",
        "load",
        "loading",
        "register",
        "registry",
        "match",
        "serve",
        "handle",
        "auth",
        "login",
        "save",
        "update",
        "delete",
        "insert",
        "query",
        "render",
        "parse",
        "validate",
    }
)

_DEF_LINE = re.compile(
    r"^(\s*)(async\s+def|def|class|function|fn|func|pub\s+fn)\s+([A-Za-z_][\w]*)"
)


@dataclass
class SymbolHit:
    line: int  # 0-based
    name: str
    kind: str  # def|class|...
    indent: int
    score: float


def extract_intent_terms(user_prompt: str) -> list[str]:
    """Tokenize prompt keeping domain verbs; drop pure filler."""
    stop = {
        "the",
        "a",
        "an",
        "and",
        "or",
        "for",
        "to",
        "of",
        "in",
        "on",
        "with",
        "from",
        "how",
        "what",
        "why",
        "this",
        "that",
        "make",
        "show",
        "explain",
        "about",
        "using",
        "please",
        "deck",
        "slides",
        "cards",
        "social",
        "presentation",
        "code",
        "repo",
        "repository",
        "technical",
        "conference",
        "lifecycle",
        "entry",
        "request",  # keep http via other tokens; request alone is noisy
        "model",  # too generic alone in path scoring — still kept for content
    }
    # NOTE: create/write intentionally NOT in stop
    raw = re.findall(r"[a-zA-Z_][a-zA-Z0-9_]{2,}", (user_prompt or "").lower())
    out: list[str] = []
    for t in raw:
        if t in stop and t not in INTENT_VERBS:
            continue
        if t not in out:
            out.append(t)
    return out[:32]


def find_symbols(lines: list[str]) -> list[SymbolHit]:
    hits: list[SymbolHit] = []
    for i, ln in enumerate(lines):
        m = _DEF_LINE.match(ln)
        if not m:
            continue
        indent = len(m.group(1).expandtabs(4))
        kind = m.group(2).replace("async ", "").strip()
        name = m.group(3)
        hits.append(SymbolHit(line=i, name=name, kind=kind, indent=indent, score=0.0))
    return hits


def score_symbol(hit: SymbolHit, intent: list[str], rel_path: str = "") -> float:
    name_l = hit.name.lower()
    path_l = rel_path.lower()
    score = 0.0
    for t in intent:
        if t == name_l or name_l.endswith(t) or t in name_l:
            score += 25
        if f"_{t}" in name_l or name_l.startswith(f"_{t}"):
            score += 15
    # Strong prior for CRUD / HTTP entrypoints
    if name_l in INTENT_VERBS:
        score += 12
    if name_l in {"create", "write", "unlink", "dispatch", "_dispatch", "_match", "_serve_db", "route"}:
        score += 20
    # Private helpers less interesting unless intent matches
    if name_l.startswith("_") and score < 20:
        score -= 3
    # Path synergy
    if "orm" in path_l and name_l in {"create", "write", "unlink", "search", "browse"}:
        score += 10
    if "http" in path_l and any(x in name_l for x in ("dispatch", "route", "match", "serve", "call")):
        score += 10
    # Prefer methods over giant classes for cards
    if hit.kind == "class":
        score -= 2
    return score


def _skip_docstring(lines: list[str], start: int) -> int:
    """If method body starts with docstring, return index of first real code line."""
    i = start + 1
    n = len(lines)
    # skip blank
    while i < n and not lines[i].strip():
        i += 1
    if i >= n:
        return start
    s = lines[i].strip()
    if s.startswith('"""') or s.startswith("'''"):
        quote = s[:3]
        if s.count(quote) >= 2 and len(s) > 3:
            return i  # single-line docstring — still include signature; body after
        i += 1
        while i < n:
            if quote in lines[i]:
                return i
            i += 1
        return start
    if s.startswith("#"):
        while i < n and (not lines[i].strip() or lines[i].strip().startswith("#")):
            i += 1
        return max(start, i - 1)
    return start


def method_window(
    lines: list[str],
    start: int,
    *,
    max_lines: int = 36,
    min_code_lines: int = 8,
) -> tuple[int, int]:
    """
    Return 0-based [start, end) covering signature + meaningful body.
    Extends past pure docstring so cards show implementation.
    """
    n = len(lines)
    if start < 0 or start >= n:
        return 0, min(max_lines, n)

    m = _DEF_LINE.match(lines[start])
    base_indent = len(m.group(1).expandtabs(4)) if m else 0

    # Find end of method: next def/class at same or lower indent, or max_lines
    end = start + 1
    while end < n and end - start < max_lines * 2:
        ln = lines[end]
        if ln.strip():
            mm = _DEF_LINE.match(ln)
            if mm:
                ind = len(mm.group(1).expandtabs(4))
                if ind <= base_indent and end > start:
                    break
        end += 1

    # Prefer a window that includes code after docstring
    body_start = _skip_docstring(lines, start)
    # If docstring is huge, start at signature and extend to include body after doc
    win_end = min(n, max(start + max_lines, body_start + min_code_lines + 1))
    win_end = min(win_end, end, start + max_lines + 12)

    # If still mostly docstring, expand further into body
    chunk = lines[start:win_end]
    codeish = sum(
        1
        for ln in chunk
        if ln.strip()
        and not ln.strip().startswith("#")
        and not ln.strip().startswith('"""')
        and not ln.strip().startswith("'''")
        and not ln.strip().startswith(":")
        and not ln.strip().startswith("*")
        and not ln.strip().startswith(":param")
        and not ln.strip().startswith(":return")
        and not ln.strip().startswith(":raise")
    )
    if codeish < min_code_lines and end > win_end:
        win_end = min(end, start + max_lines + 24)

    return start, max(start + 1, win_end)


def pick_best_window(
    lines: list[str],
    intent: list[str],
    *,
    rel_path: str = "",
    max_lines: int = 36,
) -> tuple[int, int, str]:
    """
    Pick best symbol window. Returns 1-based inclusive (start_line, end_line, symbol_name).
    """
    hits = find_symbols(lines)
    if not hits:
        # fallback: first non-empty non-comment
        for i, ln in enumerate(lines):
            s = ln.strip()
            if s and not s.startswith("#") and "copyright" not in s.lower():
                a, b = i, min(len(lines), i + max_lines)
                return a + 1, b, "snippet"
        return 1, min(len(lines), max_lines), "snippet"

    # Prefer higher score; break ties by intent-verb order then earlier line
    intent_set = set(intent)
    verb_rank = {v: i for i, v in enumerate(("create", "write", "unlink", "dispatch", "route"))}

    def sort_key(h: SymbolHit) -> tuple:
        sc = score_symbol(h, intent, rel_path)
        vr = verb_rank.get(h.name.lower(), 99)
        return (sc, -vr if h.name.lower() in intent_set else -50, -h.line)

    ranked = sorted(hits, key=sort_key, reverse=True)
    best = ranked[0]

    a, b = method_window(lines, best.line, max_lines=max_lines)
    return a + 1, b, best.name


def caption_for(
    symbol: str,
    path: str,
    lines: list[str],
    start_1: int,
    end_1: int,
    user_prompt: str,
) -> str:
    """Human teaching caption, not robotic 'Answers «…»'."""
    chunk = lines[start_1 - 1 : end_1]
    doc = ""
    for i, ln in enumerate(chunk):
        s = ln.strip()
        if s.startswith('"""') or s.startswith("'''"):
            doc = s.strip("\"' \t")
            if len(doc) < 8 and i + 1 < len(chunk):
                doc = chunk[i + 1].strip().strip("\"'")
            break
    doc = re.sub(r"\s+", " ", doc)[:120]
    base = f"`{symbol}` in `{path}`"
    if doc:
        return f"{base} — {doc}"
    # one-line from prompt angle
    short = re.sub(r"\s+", " ", user_prompt).strip()[:80]
    return f"{base} — selected for: {short}"


def content_symbol_boost(text: str, intent: list[str]) -> float:
    """Boost file score if it defines intent symbols."""
    boost = 0.0
    for t in intent:
        if t not in INTENT_VERBS and t not in {"http", "orm", "api", "cli", "field"}:
            continue
        if re.search(rf"^\s*(async\s+def|def)\s+{re.escape(t)}\b", text, re.M):
            boost += 40
        elif re.search(rf"^\s*(async\s+def|def)\s+\w*{re.escape(t)}\w*\b", text, re.M):
            boost += 15
    return boost
