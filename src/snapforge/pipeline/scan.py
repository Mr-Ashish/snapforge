"""Repo scanning and deterministic highlight selection."""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field
from pathlib import Path

SKIP_DIR_NAMES = {
    ".git",
    "node_modules",
    "vendor",
    "dist",
    "build",
    ".venv",
    "venv",
    "__pycache__",
    ".tox",
    ".mypy_cache",
    ".pytest_cache",
    "coverage",
    "htmlcov",
    "translations",
    "i18n",
    "locale",
    "static",
    "assets",
    "fonts",
    "img",
    "images",
    "thirdparty",
    "third_party",
    "external",
}

# Prefer these path hints for high-signal code (ordered)
PREFERRED_GLOBS = [
    "**/models.py",
    "**/http.py",
    "**/api.py",
    "**/main.py",
    "**/cli.py",
    "**/server.py",
    "**/app.py",
    "**/loading.py",
    "**/registry.py",
    "**/fields.py",
    "**/router*.py",
    "**/handler*.py",
    "**/service*.py",
    "**/controller*.py",
    "**/index.ts",
    "**/index.js",
    "**/main.go",
    "**/lib.rs",
    "**/main.rs",
]

LANG_BY_EXT = {
    ".py": "python",
    ".js": "javascript",
    ".jsx": "javascript",
    ".ts": "typescript",
    ".tsx": "typescript",
    ".go": "go",
    ".rs": "rust",
    ".rb": "ruby",
    ".java": "java",
    ".kt": "kotlin",
    ".swift": "swift",
    ".cs": "csharp",
    ".cpp": "cpp",
    ".c": "c",
    ".sh": "bash",
    ".bash": "bash",
    ".zsh": "bash",
    ".sql": "sql",
    ".yml": "yaml",
    ".yaml": "yaml",
    ".toml": "toml",
    ".md": "markdown",
    ".json": "json",
}


@dataclass
class Snippet:
    id: str
    path: str
    start_line: int
    end_line: int
    title: str
    caption: str
    language: str
    kind: str = "explain"
    path_b: str | None = None
    start_line_b: int | None = None
    end_line_b: int | None = None
    code: str | None = None
    code_b: str | None = None


@dataclass
class Slide:
    title: str
    bullets: list[str] = field(default_factory=list)
    snippet_id: str | None = None


@dataclass
class Plan:
    repo: str
    theme: str
    snippets: list[Snippet] = field(default_factory=list)
    slides: list[Slide] = field(default_factory=list)
    user_prompt: str = ""

    def to_dict(self) -> dict:
        return {
            "repo": self.repo,
            "theme": self.theme,
            "user_prompt": self.user_prompt,
            "snippets": [asdict(s) for s in self.snippets],
            "slides": [asdict(s) for s in self.slides],
        }


def detect_repo_name(root: Path, fallback: str = "local/repo") -> str:
    git_config = root / ".git" / "config"
    if git_config.is_file():
        text = git_config.read_text(errors="ignore")
        m = re.search(r"url\s*=\s*.*[:/]([^/\s]+)/([^/\s]+?)(?:\.git)?\s*$", text, re.M)
        if m:
            return f"{m.group(1)}/{m.group(2)}"
    # package / setup hints
    for name in ("pyproject.toml", "package.json", "setup.py", "Cargo.toml", "go.mod"):
        if (root / name).exists():
            return f"local/{root.name}"
    return fallback if fallback else f"local/{root.name}"


def _should_skip_dir(name: str) -> bool:
    return name in SKIP_DIR_NAMES or name.startswith(".")


def iter_source_files(root: Path, limit: int = 4000) -> list[Path]:
    files: list[Path] = []
    for p in root.rglob("*"):
        if not p.is_file():
            continue
        if any(_should_skip_dir(part) for part in p.parts):
            continue
        if p.suffix.lower() not in LANG_BY_EXT:
            continue
        if p.stat().st_size > 400_000:
            continue
        # skip pure translation / po noise even if under allowed tree
        if p.suffix in {".po", ".mo", ".min.js", ".map"}:
            continue
        files.append(p)
        if len(files) >= limit:
            break
    return files


def _score_path(path: Path, root: Path) -> float:
    rel = str(path.relative_to(root)).lower()
    score = 0.0
    # Prefer shorter, core paths
    score += max(0, 20 - rel.count("/"))
    keywords = (
        "model",
        "http",
        "api",
        "cli",
        "server",
        "router",
        "service",
        "field",
        "registry",
        "loading",
        "orm",
        "auth",
        "main",
        "app",
        "controller",
        "handler",
    )
    for kw in keywords:
        if kw in rel:
            score += 8
    parts = path.parts
    if "tests" in parts or "test" in parts or path.name.startswith("test_"):
        score -= 15
    if "migration" in rel or "i18n" in rel:
        score -= 10
    # language preference slightly toward python/ts for monorepos
    if path.suffix == ".py":
        score += 2
    return score


def _extract_window(lines: list[str], center: int, window: int = 28) -> tuple[int, int]:
    n = len(lines)
    if n == 0:
        return 1, 1
    half = window // 2
    start = max(0, center - half)
    end = min(n, start + window)
    start = max(0, end - window)
    return start + 1, end  # 1-based inclusive end


def _find_interesting_line(lines: list[str]) -> int:
    patterns = [
        re.compile(r"^\s*(def |class |async def |export |function |fn |pub fn |func )"),
        re.compile(r"^\s*@\w+"),
        re.compile(r"^\s*(public |private |protected ).*\("),
    ]
    for i, line in enumerate(lines):
        for pat in patterns:
            if pat.search(line):
                return i
    # fallback: first non-empty non-comment
    for i, line in enumerate(lines):
        s = line.strip()
        if s and not s.startswith("#") and not s.startswith("//"):
            return i
    return 0


def _caption_for(path: Path, lines: list[str], start: int, end: int) -> str:
    chunk = "\n".join(lines[start - 1 : end])
    first = next((ln.strip() for ln in chunk.splitlines() if ln.strip()), path.name)
    return f"Key surface in `{path.as_posix()}`: {first[:100]}"


def build_deterministic_plan(
    root: Path,
    *,
    repo: str | None = None,
    theme: str = "dracula",
    max_snippets: int = 8,
) -> Plan:
    root = root.resolve()
    repo_name = repo or detect_repo_name(root)
    files = iter_source_files(root)
    ranked = sorted(files, key=lambda p: _score_path(p, root), reverse=True)

    snippets: list[Snippet] = []
    seen_paths: set[str] = set()
    for path in ranked:
        if len(snippets) >= max_snippets:
            break
        rel = path.relative_to(root).as_posix()
        if rel in seen_paths:
            continue
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        lines = text.splitlines()
        if len(lines) < 5:
            continue
        center = _find_interesting_line(lines)
        start, end = _extract_window(lines, center, window=28)
        # shrink empty trailing
        while end > start and not lines[end - 1].strip():
            end -= 1
        code = "\n".join(lines[start - 1 : end])
        lang = LANG_BY_EXT.get(path.suffix.lower(), "text")
        sid = re.sub(r"[^a-z0-9]+", "-", Path(rel).stem.lower()).strip("-")[:40]
        if not sid:
            sid = f"snip-{len(snippets)+1}"
        # unique id
        base = sid
        i = 2
        while any(s.id == sid for s in snippets):
            sid = f"{base}-{i}"
            i += 1
        title = f"{path.name}:{start}-{end}"
        snippets.append(
            Snippet(
                id=sid,
                path=rel,
                start_line=start,
                end_line=end,
                title=title,
                caption=_caption_for(path, lines, start, end),
                language=lang,
                kind="explain",
                code=code,
            )
        )
        seen_paths.add(rel)

    # Optional compare: first two python snippets
    py = [s for s in snippets if s.language == "python"]
    if len(py) >= 2 and len(snippets) < max_snippets + 1:
        a, b = py[0], py[1]
        snippets.append(
            Snippet(
                id="compare-core",
                path=a.path,
                start_line=a.start_line,
                end_line=a.end_line,
                title=f"{Path(a.path).name} vs {Path(b.path).name}",
                caption="Side-by-side look at two core modules in this repo.",
                language="python",
                kind="compare",
                path_b=b.path,
                start_line_b=b.start_line,
                end_line_b=b.end_line,
                code=a.code,
                code_b=b.code,
            )
        )

    slides = [
        Slide(
            title=f"Welcome to {repo_name}",
            bullets=[
                "Visual pack generated by Snapforge",
                "Highest-ROI code cards + explainers",
                "Open-source renderers (Pillow / Silicon / Freeze)",
            ],
            snippet_id=None,
        ),
        Slide(
            title="Architecture slice",
            bullets=[s.title for s in snippets[:4]] or ["No snippets found"],
            snippet_id=snippets[0].id if snippets else None,
        ),
    ]
    for s in snippets[:5]:
        slides.append(
            Slide(
                title=s.title,
                bullets=[s.caption, f"File: {s.path}", f"Lines {s.start_line}–{s.end_line}"],
                snippet_id=s.id,
            )
        )
    slides.append(
        Slide(
            title="Next steps",
            bullets=[
                "Share cards on social / docs",
                "Embed in onboarding decks",
                "Re-run with Hermes for smarter picks",
            ],
            snippet_id=None,
        )
    )

    return Plan(repo=repo_name, theme=theme, snippets=snippets, slides=slides)


def load_snippet_code(root: Path, snippet: Snippet) -> Snippet:
    """Fill code fields from disk using line ranges."""
    path = root / snippet.path
    if path.is_file():
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
        snippet.code = "\n".join(lines[snippet.start_line - 1 : snippet.end_line])
    if snippet.path_b and snippet.start_line_b and snippet.end_line_b:
        path_b = root / snippet.path_b
        if path_b.is_file():
            lines_b = path_b.read_text(encoding="utf-8", errors="replace").splitlines()
            snippet.code_b = "\n".join(lines_b[snippet.start_line_b - 1 : snippet.end_line_b])
    return snippet


def workspace_summary(root: Path, max_files: int = 40) -> str:
    root = root.resolve()
    files = iter_source_files(root, limit=2000)
    ranked = sorted(files, key=lambda p: _score_path(p, root), reverse=True)[:max_files]
    readme = ""
    for name in ("README.md", "README.rst", "README.txt", "README"):
        rp = root / name
        if rp.is_file():
            readme = rp.read_text(encoding="utf-8", errors="replace")[:2500]
            break
    listing = "\n".join(f"- {p.relative_to(root).as_posix()}" for p in ranked)
    return (
        f"Root: {root}\n"
        f"Repo: {detect_repo_name(root)}\n"
        f"Tracked source files (sample): {len(files)}+\n\n"
        f"## README (truncated)\n{readme}\n\n"
        f"## High-signal paths\n{listing}\n"
    )
