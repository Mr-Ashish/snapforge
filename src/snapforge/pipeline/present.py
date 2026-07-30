"""Generate presenterm / reveal-friendly Markdown decks."""

from __future__ import annotations

from pathlib import Path

from snapforge.pipeline.scan import Plan


def write_presentation(plan: Plan, out_path: Path, assets_rel: str = "cards") -> Path:
    """Write a presenterm-compatible Markdown presentation."""
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    lines: list[str] = [
        "---",
        f"title: {plan.repo} — Snapforge deck",
        "author: Snapforge",
        "---",
        "",
    ]
    snippet_by_id = {s.id: s for s in plan.snippets}
    for i, slide in enumerate(plan.slides):
        if i > 0:
            lines.append("---")
            lines.append("")
        lines.append(f"# {slide.title}")
        lines.append("")
        for b in slide.bullets:
            lines.append(f"- {b}")
        lines.append("")
        if slide.snippet_id and slide.snippet_id in snippet_by_id:
            sn = snippet_by_id[slide.snippet_id]
            img = f"{assets_rel}/{sn.id}.png"
            lines.append(f"![{sn.title}]({img})")
            lines.append("")
            if sn.caption:
                lines.append(f"*{sn.caption}*")
                lines.append("")
            # Also embed code for presenterm syntax highlight
            if sn.code:
                lang = sn.language or ""
                lines.append(f"```{lang}")
                lines.append(sn.code.rstrip())
                lines.append("```")
                lines.append("")
    out_path.write_text("\n".join(lines), encoding="utf-8")
    return out_path


def write_snippets_library(plan: Plan, out_dir: Path) -> list[Path]:
    """Write each snippet as markdown for massCode / docs reuse."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    for sn in plan.snippets:
        p = out_dir / f"{sn.id}.md"
        body = [
            f"# {sn.title}",
            "",
            sn.caption or "",
            "",
            f"- path: `{sn.path}`",
            f"- lines: {sn.start_line}–{sn.end_line}",
            f"- kind: {sn.kind}",
            "",
            f"```{sn.language or ''}",
            (sn.code or "").rstrip(),
            "```",
            "",
        ]
        p.write_text("\n".join(body), encoding="utf-8")
        written.append(p)
    return written
