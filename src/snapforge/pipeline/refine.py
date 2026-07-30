"""Refine LLM/keyword snippet windows toward real method bodies."""

from __future__ import annotations

import re
from pathlib import Path

from snapforge.pipeline.paths import resolve_repo_path
from snapforge.pipeline.prompt_plan import build_slides
from snapforge.pipeline.scan import Plan, Snippet
from snapforge.pipeline.symbols import (
    caption_for,
    extract_intent_terms,
    method_window,
    pick_best_window,
)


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

    intent = extract_intent_terms(user_prompt)
    # Always re-pick best window for this file under the user prompt
    start_l, end_l, symbol = pick_best_window(lines, intent, rel_path=sn.path)

    # If plan already pointed at a strong def line matching intent, prefer extending it
    if 1 <= sn.start_line <= len(lines):
        ln = lines[sn.start_line - 1]
        m = re.match(r"^\s*(async\s+def|def|class)\s+(\w+)", ln)
        if m:
            name = m.group(2).lower()
            if name in intent or name in {"create", "write", "unlink", "dispatch"}:
                a, b = method_window(lines, sn.start_line - 1)
                start_l, end_l, symbol = a + 1, b, m.group(2)

    sn.start_line = start_l
    sn.end_line = end_l
    sn.code = "\n".join(lines[start_l - 1 : end_l])
    sn.title = f"{symbol} · {path.name}:{start_l}-{end_l}"
    sn.caption = caption_for(symbol, sn.path, lines, start_l, end_l, user_prompt)

    if sn.path_b and sn.start_line_b and sn.end_line_b:
        path_b = root / sn.path_b
        if path_b.is_file():
            lines_b = path_b.read_text(encoding="utf-8", errors="replace").splitlines()
            sn.code_b = "\n".join(lines_b[sn.start_line_b - 1 : sn.end_line_b])
    return sn


def refine_plan(root: Path, plan: Plan) -> Plan:
    from snapforge.pipeline.prompt_plan import _ensure_crud_coverage
    from snapforge.pipeline.symbols import extract_intent_terms

    prompt = plan.user_prompt or ""
    refined: list[Snippet] = []
    for s in plan.snippets:
        rs = refine_snippet(root, s, prompt)
        if rs.code and rs.code.strip():
            refined.append(rs)
    plan.snippets = refined
    # Same CRUD guarantees for Hermes/LLM plans as offline planner
    tokens = extract_intent_terms(prompt)
    _ensure_crud_coverage(
        root,
        plan.snippets,
        tokens,
        prompt,
        max_snippets=max(8, len(plan.snippets) + 2),
    )
    # Slides must reflect refined line ranges / titles
    plan.slides = build_slides(plan.repo, prompt, plan.snippets)
    return plan
