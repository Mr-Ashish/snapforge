"""Turn a free-text user prompt into a visual Plan (LLM or keyword fallback)."""

from __future__ import annotations

import json
import os
import re
import subprocess
import urllib.error
import urllib.request
from pathlib import Path

from snapforge.pipeline.scan import (
    LANG_BY_EXT,
    Plan,
    Slide,
    Snippet,
    build_deterministic_plan,
    detect_repo_name,
    iter_source_files,
    workspace_summary,
)


def _score_against_prompt(path: Path, root: Path, tokens: list[str]) -> float:
    rel = path.relative_to(root).as_posix().lower()
    score = 0.0
    for t in tokens:
        if t in rel:
            score += 12
        if t in path.stem.lower():
            score += 8
    # small base preference for core-ish names
    for kw in ("model", "http", "api", "orm", "cli", "loading", "registry", "field"):
        if kw in rel:
            score += 2
    if "/test" in rel or rel.startswith("test"):
        score -= 12
    return score


def _tokenize_prompt(user_prompt: str) -> list[str]:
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
        "create",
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
    }
    raw = re.findall(r"[a-zA-Z_][a-zA-Z0-9_]{2,}", user_prompt.lower())
    return [t for t in raw if t not in stop][:24]


def plan_from_user_prompt(
    root: Path,
    user_prompt: str,
    *,
    theme: str = "dracula",
    max_snippets: int = 8,
    repo: str | None = None,
) -> Plan:
    """
    Deterministic, offline planner steered by user prompt keywords.
    Used when Hermes/OpenRouter is unavailable or as fallback.
    """
    root = root.resolve()
    tokens = _tokenize_prompt(user_prompt)
    files = iter_source_files(root)
    if tokens:
        ranked = sorted(
            files,
            key=lambda p: _score_against_prompt(p, root, tokens),
            reverse=True,
        )
        # if nothing scores, fall back to generic deterministic
        if ranked and _score_against_prompt(ranked[0], root, tokens) <= 0:
            base = build_deterministic_plan(
                root, repo=repo, theme=theme, max_snippets=max_snippets
            )
            base.repo = repo or base.repo
            return _attach_prompt(base, user_prompt)
    else:
        base = build_deterministic_plan(
            root, repo=repo, theme=theme, max_snippets=max_snippets
        )
        return _attach_prompt(base, user_prompt)

    repo_name = repo or detect_repo_name(root)
    snippets: list[Snippet] = []
    seen: set[str] = set()
    for path in ranked:
        if len(snippets) >= max_snippets:
            break
        rel = path.relative_to(root).as_posix()
        if rel in seen:
            continue
        # Prefer positive prompt relevance; allow fill only if we have nothing yet
        sc = _score_against_prompt(path, root, tokens) if tokens else 1
        if tokens and sc <= 0 and len(snippets) >= max(2, max_snippets // 2):
            break
        if tokens and sc <= 0 and len(snippets) > 0:
            # skip pure noise once we have some matches
            continue
        try:
            lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            continue
        if len(lines) < 5:
            continue
        # bias window toward lines matching tokens
        center = 0
        for i, line in enumerate(lines):
            low = line.lower()
            if any(t in low for t in tokens):
                center = i
                break
        else:
            for i, line in enumerate(lines):
                if re.match(r"^\s*(def |class |async def |function |fn |func )", line):
                    center = i
                    break
        window = 28
        start = max(0, center - window // 2)
        end = min(len(lines), start + window)
        start = max(0, end - window)
        start_l, end_l = start + 1, end
        code = "\n".join(lines[start:end])
        lang = LANG_BY_EXT.get(path.suffix.lower(), "text")
        sid = re.sub(r"[^a-z0-9]+", "-", path.stem.lower()).strip("-")[:40] or f"s{len(snippets)}"
        base_id = sid
        n = 2
        while any(s.id == sid for s in snippets):
            sid = f"{base_id}-{n}"
            n += 1
        matched = [t for t in tokens if t in rel.lower() or t in code.lower()][:5]
        why = ", ".join(matched) if matched else "core surface"
        snippets.append(
            Snippet(
                id=sid,
                path=rel,
                start_line=start_l,
                end_line=end_l,
                title=f"{path.name}:{start_l}-{end_l}",
                caption=f"Answers «{user_prompt[:80]}» — focus: {why}",
                language=lang,
                kind="explain",
                code=code,
            )
        )
        seen.add(rel)

    slides = [
        Slide(
            title=f"Snapforge · {repo_name}",
            bullets=[
                f"Prompt: {user_prompt[:160]}",
                f"{len(snippets)} visual cards",
                "Open-source renderers (Pillow / Silicon / Freeze)",
            ],
        ),
        Slide(
            title="What we'll cover",
            bullets=[s.title for s in snippets[:6]] or ["No matches — broaden prompt"],
            snippet_id=snippets[0].id if snippets else None,
        ),
    ]
    for s in snippets[:6]:
        slides.append(
            Slide(
                title=s.title,
                bullets=[s.caption, f"`{s.path}` L{s.start_line}–{s.end_line}"],
                snippet_id=s.id,
            )
        )
    slides.append(
        Slide(
            title="Takeaways",
            bullets=[
                "Use cards in docs, social, and talks",
                "Re-run with a sharper prompt for a different slice",
                "Enable --hermes for LLM-planned selections",
            ],
        )
    )
    return Plan(
        repo=repo_name,
        theme=theme,
        snippets=snippets,
        slides=slides,
        user_prompt=user_prompt,
    )


def _attach_prompt(plan: Plan, user_prompt: str) -> Plan:
    plan.user_prompt = user_prompt
    # prepend prompt context slide
    plan.slides.insert(
        0,
        Slide(
            title="User intent",
            bullets=[user_prompt[:200], f"{len(plan.snippets)} planned cards"],
        ),
    )
    return plan


def llm_plan(
    root: Path,
    user_prompt: str,
    *,
    theme: str = "dracula",
    max_snippets: int = 8,
    agent_root: Path | None = None,
    hermes_home: Path | None = None,
    model: str | None = None,
    timeout: int = 300,
    use_hermes: bool = True,
) -> Plan | None:
    """
    Ask Hermes (-z) or OpenRouter chat to produce a plan JSON for the user prompt.
    Returns None on failure (caller should fallback).
    """
    api_key = os.environ.get("OPENROUTER_API_KEY", "")
    if not api_key:
        return None

    agent_root = agent_root or Path(__file__).resolve().parents[3]
    tpl_path = agent_root / "agent" / "snap-prompt.md"
    if not tpl_path.is_file():
        return None
    tpl = tpl_path.read_text(encoding="utf-8")
    context = workspace_summary(root)
    prompt = (
        tpl.replace("{{USER_PROMPT}}", user_prompt)
        .replace("{{MAX_SNIPPETS}}", str(max_snippets))
        .replace("{{THEME}}", theme)
        .replace("{{CONTEXT}}", context)
    )
    model = model or os.environ.get("SNAPFORGE_MODEL") or os.environ.get("OPENROUTER_MODEL") or "openai/gpt-4o-mini"

    raw = ""
    if use_hermes:
        hermes = _which("hermes")
        if hermes:
            raw = _hermes_z(hermes, prompt, root, agent_root, hermes_home, model, timeout, api_key)
    if not raw:
        raw = _openrouter_chat(prompt, model, api_key)

    data = extract_json_object(raw)
    if not data:
        return None
    from snapforge.pipeline.execute import plan_from_dict

    data.setdefault("theme", theme)
    data.setdefault("repo", detect_repo_name(root))
    data["user_prompt"] = user_prompt
    try:
        return plan_from_dict(data)
    except Exception:
        return None


def extract_json_object(text: str) -> dict | None:
    text = (text or "").strip()
    if not text:
        return None
    if "```" in text:
        for part in text.split("```"):
            p = part.strip()
            if p.startswith("json"):
                p = p[4:].strip()
            if p.startswith("{"):
                text = p
                break
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end <= start:
        return None
    try:
        return json.loads(text[start : end + 1])
    except json.JSONDecodeError:
        return None


def _which(name: str) -> str | None:
    from shutil import which

    return which(name)


def _hermes_z(
    hermes: str,
    prompt: str,
    workspace: Path,
    agent_root: Path,
    hermes_home: Path | None,
    model: str,
    timeout: int,
    api_key: str,
) -> str:
    home = Path(hermes_home or (agent_root / ".snapforge-hermes-home"))
    home.mkdir(parents=True, exist_ok=True)
    (home / "memories").mkdir(exist_ok=True)
    (home / "logs").mkdir(exist_ok=True)
    for name in ("config.yaml", "SOUL.md"):
        src = agent_root / "agent" / name
        if src.is_file():
            (home / name).write_text(src.read_text(encoding="utf-8"), encoding="utf-8")
    envf = home / ".env"
    envf.write_text(f"OPENROUTER_API_KEY={api_key}\n", encoding="utf-8")
    envf.chmod(0o600)
    mem = home / "memories" / "MEMORY.md"
    if not mem.is_file():
        seed = agent_root / "agent" / "MEMORY.seed.md"
        mem.write_text(
            seed.read_text(encoding="utf-8") if seed.is_file() else "# memory\n",
            encoding="utf-8",
        )
    env = os.environ.copy()
    env["HERMES_HOME"] = str(home)
    env["OPENROUTER_API_KEY"] = api_key
    try:
        proc = subprocess.run(
            [
                hermes,
                "-z",
                prompt,
                "--provider",
                "openrouter",
                "--model",
                model,
                "-t",
                "terminal",
            ],
            cwd=str(workspace),
            env=env,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        if proc.returncode == 0 and proc.stdout.strip():
            return proc.stdout
    except (subprocess.SubprocessError, OSError):
        return ""
    return ""


def _openrouter_chat(prompt: str, model: str, api_key: str) -> str:
    body = json.dumps(
        {
            "model": model,
            "messages": [
                {
                    "role": "system",
                    "content": (
                        "You are Snapforge. Reply with valid JSON only matching the "
                        "requested schema. No markdown fences."
                    ),
                },
                {"role": "user", "content": prompt},
            ],
            "temperature": 0.2,
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        "https://openrouter.ai/api/v1/chat/completions",
        data=body,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://github.com/Mr-Ashish/snapforge",
            "X-Title": "Snapforge",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        return data["choices"][0]["message"]["content"]
    except (urllib.error.URLError, TimeoutError, KeyError, json.JSONDecodeError):
        return ""
