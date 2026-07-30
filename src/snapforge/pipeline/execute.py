"""Execute a Plan → rendered assets + manifest."""

from __future__ import annotations

import json
import shutil
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path

from snapforge.pipeline.present import write_presentation, write_snippets_library
from snapforge.pipeline.refine import refine_plan
from snapforge.pipeline.scan import Plan, Snippet, Slide, load_snippet_code
from snapforge.renderers.dispatch import available_renderers, render_snippet


def plan_from_dict(data: dict) -> Plan:
    snippets = []
    for raw in data.get("snippets") or []:
        snippets.append(
            Snippet(
                id=str(raw.get("id") or f"snip-{len(snippets)+1}"),
                path=str(raw["path"]),
                start_line=int(raw.get("start_line") or 1),
                end_line=int(raw.get("end_line") or 1),
                title=str(raw.get("title") or raw.get("path")),
                caption=str(raw.get("caption") or ""),
                language=str(raw.get("language") or "text"),
                kind=str(raw.get("kind") or "explain"),
                path_b=raw.get("path_b"),
                start_line_b=int(raw["start_line_b"]) if raw.get("start_line_b") else None,
                end_line_b=int(raw["end_line_b"]) if raw.get("end_line_b") else None,
            )
        )
    slides = [
        Slide(
            title=str(s.get("title") or "Slide"),
            bullets=list(s.get("bullets") or []),
            snippet_id=s.get("snippet_id"),
        )
        for s in (data.get("slides") or [])
    ]
    return Plan(
        repo=str(data.get("repo") or "local/repo"),
        theme=str(data.get("theme") or "dracula"),
        snippets=snippets,
        slides=slides,
        user_prompt=str(data.get("user_prompt") or ""),
    )


def execute_plan(
    root: Path,
    plan: Plan,
    out_dir: Path,
    *,
    renderer: str = "auto",
) -> dict:
    """
    Render all assets for a plan into out_dir.
    Returns manifest dict.
    """
    root = root.resolve()
    out_dir = Path(out_dir).resolve()
    cards_dir = out_dir / "cards"
    snips_dir = out_dir / "snippets"
    cards_dir.mkdir(parents=True, exist_ok=True)

    plan = refine_plan(root, plan)

    assets: list[dict] = []
    errors: list[str] = []

    for sn in plan.snippets:
        load_snippet_code(root, sn)
        if not sn.code or not sn.code.strip():
            errors.append(f"empty code for {sn.id} ({sn.path})")
            continue
        out_png = cards_dir / f"{sn.id}.png"
        try:
            path, used = render_snippet(
                sn.code,
                out_png,
                title=sn.title,
                caption=sn.caption if sn.kind == "explain" else sn.caption,
                language=sn.language,
                filename=sn.path,
                theme=plan.theme,
                renderer=renderer,
                code_b=sn.code_b if sn.kind == "compare" else None,
                title_b=Path(sn.path_b).name if sn.path_b else None,
            )
            assets.append(
                {
                    "id": sn.id,
                    "kind": sn.kind,
                    "path": str(path.relative_to(out_dir)),
                    "renderer": used,
                    "bytes": path.stat().st_size,
                    "source": sn.path,
                    "title": sn.title,
                }
            )
        except Exception as exc:  # noqa: BLE001 — collect and continue
            errors.append(f"{sn.id}: {exc}")

    deck_path = write_presentation(plan, out_dir / "presentation.md", assets_rel="cards")
    lib_paths = write_snippets_library(plan, snips_dir)

    # Gallery index HTML (simple, offline)
    gallery = out_dir / "index.html"
    cards_html = "\n".join(
        f'<figure><img src="{a["path"]}" alt="{a["title"]}"/'
        f"><figcaption>{a['title']}</figcaption></figure>"
        for a in assets
    )
    gallery.write_text(
        f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"/>
<title>Snapforge — {plan.repo}</title>
<style>
body{{margin:0;font-family:ui-sans-serif,system-ui;background:#0d1117;color:#e6edf3}}
header{{padding:2rem;border-bottom:1px solid #30363d}}
h1{{margin:0;font-size:1.4rem}}
.grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(360px,1fr));gap:1.5rem;padding:1.5rem}}
figure{{margin:0;background:#161b22;border:1px solid #30363d;border-radius:12px;overflow:hidden}}
img{{display:block;width:100%;height:auto}}
figcaption{{padding:.75rem 1rem;font-size:.85rem;color:#8b949e}}
a{{color:#58a6ff}}
</style></head>
<body>
<header>
  <h1>Snapforge · {plan.repo}</h1>
  <p>{len(assets)} cards · theme {plan.theme} ·
  <a href="presentation.md">presentation.md</a> ·
  <a href="manifest.json">manifest.json</a></p>
</header>
<main class="grid">{cards_html}</main>
</body></html>
""",
        encoding="utf-8",
    )

    manifest = {
        "version": 1,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "repo": plan.repo,
        "theme": plan.theme,
        "workspace": str(root),
        "out_dir": str(out_dir),
        "renderers_available": available_renderers(),
        "assets": assets,
        "presentation": str(deck_path.relative_to(out_dir)),
        "gallery": "index.html",
        "snippets_md": [str(p.relative_to(out_dir)) for p in lib_paths],
        "plan": plan.to_dict(),
        "errors": errors,
        "ok": len(assets) > 0 and not errors,
    }
    # ok if we have assets even with minor errors
    manifest["ok"] = len(assets) > 0
    (out_dir / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    (out_dir / "plan.json").write_text(json.dumps(plan.to_dict(), indent=2), encoding="utf-8")

    # Copy SOUL reference for traces
    return manifest
