"""Refine LLM/keyword snippet windows toward real method bodies."""

from __future__ import annotations

import re
from pathlib import Path

from snapforge.pipeline.paths import resolve_repo_path
from snapforge.pipeline.scan import Plan, Snippet


_DEF_RE = re.compile(
    r"^\s*(async\s+def|def|class|function|fn|func|pub\s+fn)\s+(\w+)",
    re.M,
)


def _interesting_ratio(lines: list[str]) -> float:
    if not lines:
        return 0.0
    codeish = 0
    for ln in lines:
        s = ln.strip()
        if not s:
            continue
        if s.startswith("#") or s.startswith('"""') or s.startswith("'''") or s.startswith("//"):
            continue
        if s.startswith("*") or s.startswith("Part of "):
            continue
        codeish += 1
    return codeish / max(1, len(lines))


def refine_snippet(root: Path, sn: Snippet, user_prompt: str = "") -> Snippet:
    fixed = resolve_repo_path(root, sn.path)
    if fixed:
        sn.path = fixed
    if sn.path_b:
        fixed_b = resolve_repo_path(root, sn.path_b)
        if fixed_b:
            sn.path_b = fixed_b
    path = root / sn.path
    if not path.is_file():
        return sn
    try:
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return sn
    if not lines:
        return sn

    window = lines[sn.start_line - 1 : sn.end_line]
    tokens = re.findall(r"[a-zA-Z_]{3,}", (user_prompt or "").lower())
    prefer = [t for t in tokens if t in {"create", "write", "unlink", "search", "read", "dispatch", "route", "http", "call", "loading", "registry"}]

    # If window is license/doc heavy or starts at 1 with low signal, re-seek
    needs = sn.start_line <= 3 or _interesting_ratio(window) < 0.35
    if not needs and not prefer:
        sn.code = "\n".join(window)
        return sn

    best_i = None
    best_score = -1
    for m in _DEF_RE.finditer("\n".join(lines)):
        # line index of match
        pos = m.start()
        line_i = "\n".join(lines)[:pos].count("\n")
        name = m.group(2).lower()
        score = 1
        for t in prefer:
            if t in name or t in lines[line_i].lower():
                score += 10
        # prefer create/write always for ORM prompts
        if name in {"create", "write", "dispatch", "_dispatch", "route"}:
            score += 5
        if score > best_score:
            best_score = score
            best_i = line_i

    if best_i is None:
        # first def/class
        for i, ln in enumerate(lines):
            if _DEF_RE.match(ln):
                best_i = i
                break
    if best_i is None:
        sn.code = "\n".join(window)
        return sn

    win = 32
    start = max(0, best_i)
    end = min(len(lines), start + win)
    sn.start_line = start + 1
    sn.end_line = end
    sn.code = "\n".join(lines[start:end])
    if sn.title.endswith(f":{sn.start_line}-{sn.end_line}") is False:
        # refresh title line range
        base = sn.title.split(":")[0]
        sn.title = f"{base}:{sn.start_line}-{sn.end_line}"
    return sn


def refine_plan(root: Path, plan: Plan) -> Plan:
    prompt = plan.user_prompt or ""
    plan.snippets = [refine_snippet(root, s, prompt) for s in plan.snippets]
    return plan
