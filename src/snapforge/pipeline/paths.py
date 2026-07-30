"""Resolve imperfect LLM paths against a real workspace."""

from __future__ import annotations

from pathlib import Path


def resolve_repo_path(root: Path, rel: str) -> str | None:
    """Return relative path that exists, or None."""
    if not rel:
        return None
    rel = rel.lstrip("./")
    direct = root / rel
    if direct.is_file():
        return Path(rel).as_posix()

    name = Path(rel).name
    # try basename search under root (bounded)
    hits: list[Path] = []
    for p in root.rglob(name):
        if not p.is_file():
            continue
        parts = set(p.parts)
        if any(x in parts for x in (".git", "node_modules", "__pycache__", ".venv")):
            continue
        hits.append(p)
        if len(hits) >= 20:
            break
    if not hits:
        return None

    # prefer path sharing the most suffix components with requested rel
    want = Path(rel).parts
    def score(p: Path) -> tuple:
        got = p.relative_to(root).parts
        # trailing overlap
        overlap = 0
        for a, b in zip(reversed(want), reversed(got)):
            if a == b:
                overlap += 1
            else:
                break
        return (overlap, -len(got))

    best = max(hits, key=score)
    return best.relative_to(root).as_posix()
