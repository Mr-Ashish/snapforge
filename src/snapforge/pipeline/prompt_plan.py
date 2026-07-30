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
from snapforge.pipeline.symbols import (
    caption_for,
    content_symbol_boost,
    extract_intent_terms,
    pick_best_window,
)


def _path_score(path: Path, root: Path, tokens: list[str]) -> float:
    rel = path.relative_to(root).as_posix().lower()
    score = 0.0
    for t in tokens:
        if t in rel:
            score += 10
        if t in path.stem.lower():
            score += 8
    # Core layout priors (monorepo-friendly)
    for kw, w in (
        ("/orm/", 18),
        ("/http", 14),
        ("/api/", 10),
        ("/cli/", 6),
        ("/modules/", 6),
        ("/service/", 6),
    ):
        if kw in rel:
            score += w
    # Noise (segment-aware — do not match pytest tmp dir names)
    parts = set(path.parts)
    if parts & {"tests", "test"} or path.name.startswith("test_"):
        score -= 25
    if "paperformat" in rel or "i18n" in rel or "/static/" in rel:
        score -= 30
    if rel.count("/") > 6:
        score -= 3
    return score


def plan_from_user_prompt(
    root: Path,
    user_prompt: str,
    *,
    theme: str = "dracula",
    max_snippets: int = 8,
    repo: str | None = None,
) -> Plan:
    """
    Deterministic, offline planner steered by user prompt intent terms.
    Symbol-first windows; content-aware ranking.
    """
    root = root.resolve()
    tokens = extract_intent_terms(user_prompt)
    files = iter_source_files(root)
    repo_name = repo or detect_repo_name(root)

    if not tokens:
        base = build_deterministic_plan(
            root, repo=repo_name, theme=theme, max_snippets=max_snippets
        )
        return _attach_prompt(base, user_prompt)

    # Score path cheaply first, then content-boost top candidates
    prelim = sorted(files, key=lambda p: _path_score(p, root, tokens), reverse=True)
    candidates = prelim[:80]  # cap content reads
    scored: list[tuple[float, Path, str, list[str]]] = []
    for path in candidates:
        rel = path.relative_to(root).as_posix()
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        if len(text) < 40:
            continue
        sc = _path_score(path, root, tokens) + content_symbol_boost(text, tokens)
        # token hits in content (bounded)
        low = text[:80_000].lower()
        for t in tokens:
            if t in low:
                sc += 3
        scored.append((sc, path, text, text.splitlines()))

    scored.sort(key=lambda x: x[0], reverse=True)
    if not scored or scored[0][0] <= 0:
        base = build_deterministic_plan(
            root, repo=repo_name, theme=theme, max_snippets=max_snippets
        )
        return _attach_prompt(base, user_prompt)

    snippets: list[Snippet] = []
    seen_paths: set[str] = set()
    seen_symbols: set[str] = set()
    stem_counts: dict[str, int] = {}

    for sc, path, _text, lines in scored:
        if len(snippets) >= max_snippets:
            break
        if sc <= 0 and len(snippets) >= 2:
            break
        rel = path.relative_to(root).as_posix()
        if rel in seen_paths:
            continue
        # diversify basenames (avoid 4× models.py noise)
        stem = path.stem.lower()
        if stem_counts.get(stem, 0) >= 2:
            continue

        start_l, end_l, symbol = pick_best_window(lines, tokens, rel_path=rel)
        sym_key = f"{rel}:{symbol}"
        if symbol in seen_symbols and symbol not in {"snippet", "Model", "Controller"}:
            # allow same symbol name only once across pack (create once, write once)
            if symbol.lower() in {"create", "write", "dispatch", "unlink"}:
                continue
        code = "\n".join(lines[start_l - 1 : end_l])
        if not code.strip():
            continue

        lang = LANG_BY_EXT.get(path.suffix.lower(), "text")
        sid = re.sub(r"[^a-z0-9]+", "-", f"{stem}-{symbol}".lower()).strip("-")[:48]
        if not sid:
            sid = f"s{len(snippets)+1}"
        base_id = sid
        n = 2
        while any(s.id == sid for s in snippets):
            sid = f"{base_id}-{n}"
            n += 1

        title = f"{symbol} · {path.name}:{start_l}-{end_l}"
        cap = caption_for(symbol, rel, lines, start_l, end_l, user_prompt)
        snippets.append(
            Snippet(
                id=sid,
                path=rel,
                start_line=start_l,
                end_line=end_l,
                title=title,
                caption=cap,
                language=lang,
                kind="explain",
                code=code,
            )
        )
        seen_paths.add(rel)
        seen_symbols.add(symbol)
        stem_counts[stem] = stem_counts.get(stem, 0) + 1

    # Ensure create+write both present when prompt asks — second pass on orm models
    _ensure_crud_coverage(root, snippets, tokens, user_prompt, max_snippets)

    slides = build_slides(repo_name, user_prompt, snippets)
    return Plan(
        repo=repo_name,
        theme=theme,
        snippets=snippets,
        slides=slides,
        user_prompt=user_prompt,
    )


def _ensure_crud_coverage(
    root: Path,
    snippets: list[Snippet],
    tokens: list[str],
    user_prompt: str,
    max_snippets: int,
) -> None:
    """If prompt wants create/write, force those method bodies into the pack."""
    from snapforge.pipeline.symbols import method_window

    want = [v for v in ("create", "write") if v in tokens or v in user_prompt.lower()]
    if not want:
        return

    def has_def(verb: str) -> bool:
        return any(re.search(rf"^\s*def\s+{re.escape(verb)}\b", s.code or "", re.M) for s in snippets)

    def find_def(verb: str) -> tuple[Path, int, list[str]] | None:
        ranked: list[Path] = []
        for p in root.rglob("*.py"):
            # Skip test *modules* only — not pytest tmp paths like test_prompt_…
            parts = set(p.parts)
            if parts & {"tests", "test", "__pycache__"}:
                continue
            if p.name.startswith("test_") or p.name.endswith("_test.py"):
                continue
            if p.stat().st_size > 2_000_000:
                continue
            ranked.append(p)
        # prefer orm / models / non-deep paths
        ranked.sort(
            key=lambda p: (
                0 if "orm" in p.parts else 1,
                0 if p.name in {"models.py", "orm.py", "model.py"} else 1,
                len(p.parts),
            )
        )
        for p in ranked:
            try:
                lines = p.read_text(encoding="utf-8", errors="replace").splitlines()
            except OSError:
                continue
            for i, ln in enumerate(lines):
                if re.match(rf"^\s*def\s+{re.escape(verb)}\b", ln):
                    return p, i, lines
        return None

    for verb in want:
        if has_def(verb):
            continue
        found = find_def(verb)
        if not found:
            continue
        core, line_i, lines = found
        a, b = method_window(lines, line_i)
        start_l, end_l = a + 1, b
        code = "\n".join(lines[start_l - 1 : end_l])
        if not code.strip():
            continue
        rel = core.relative_to(root).as_posix()
        if len(snippets) >= max_snippets:
            drop_i = next(
                (
                    i
                    for i, s in enumerate(snippets)
                    if "test" in s.path
                    or "paperformat" in s.path
                    or not any(v in (s.code or "") for v in want)
                ),
                len(snippets) - 1,
            )
            snippets.pop(drop_i)
        sid = f"orm-{verb}"
        n = 2
        while any(s.id == sid for s in snippets):
            sid = f"orm-{verb}-{n}"
            n += 1
        snippets.append(
            Snippet(
                id=sid,
                path=rel,
                start_line=start_l,
                end_line=end_l,
                title=f"{verb} · {core.name}:{start_l}-{end_l}",
                caption=caption_for(verb, rel, lines, start_l, end_l, user_prompt),
                language="python",
                kind="explain",
                code=code,
            )
        )


def build_slides(repo_name: str, user_prompt: str, snippets: list[Snippet]) -> list[Slide]:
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
            bullets=[s.title for s in snippets[:8]] or ["No matches — broaden prompt"],
            snippet_id=snippets[0].id if snippets else None,
        ),
    ]
    for s in snippets:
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
    return slides


def _attach_prompt(plan: Plan, user_prompt: str) -> Plan:
    plan.user_prompt = user_prompt
    plan.slides = build_slides(plan.repo, user_prompt, plan.snippets)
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
    """Ask Hermes (-z) or OpenRouter chat to produce a plan JSON."""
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
    model = (
        model
        or os.environ.get("SNAPFORGE_MODEL")
        or os.environ.get("OPENROUTER_MODEL")
        or "openai/gpt-4o-mini"
    )

    raw = ""
    if use_hermes:
        hermes = _which("hermes")
        if hermes:
            raw = _hermes_z(
                hermes, prompt, root, agent_root, hermes_home, model, timeout, api_key
            )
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
                        "requested schema. Prefer real method bodies (def create, def write, "
                        "dispatch) not license headers. No markdown fences."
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
