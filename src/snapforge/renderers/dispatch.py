"""Dispatch to Silicon / Freeze / Pillow based on availability."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

from snapforge.renderers.pillow_renderer import render_code_card, render_compare_card


def available_renderers() -> dict[str, bool]:
    return {
        "pillow": True,
        "silicon": bool(shutil.which("silicon")),
        "freeze": bool(shutil.which("freeze")),
        "vhs": bool(shutil.which("vhs")),
        "presenterm": bool(shutil.which("presenterm")),
    }


def _try_silicon(code: str, out: Path, language: str | None, theme: str) -> bool:
    silicon = shutil.which("silicon")
    if not silicon:
        return False
    tmp = out.with_suffix(".src.txt")
    tmp.write_text(code)
    cmd = [
        silicon,
        str(tmp),
        "-o",
        str(out),
        "--theme",
        "Dracula" if theme == "dracula" else "Monokai Extended",
        "--pad-horiz",
        "40",
        "--pad-vert",
        "40",
        "--shadow-blur-radius",
        "12",
    ]
    if language:
        cmd += ["--language", language]
    try:
        subprocess.run(cmd, check=True, capture_output=True, timeout=60)
        return out.is_file() and out.stat().st_size > 0
    except (subprocess.SubprocessError, OSError):
        return False
    finally:
        tmp.unlink(missing_ok=True)


def _try_freeze(code: str, out: Path, language: str | None) -> bool:
    freeze = shutil.which("freeze")
    if not freeze:
        return False
    tmp = out.with_suffix(".src.txt")
    # freeze uses extension for language when possible
    ext = {
        "python": ".py",
        "javascript": ".js",
        "typescript": ".ts",
        "go": ".go",
        "rust": ".rs",
        "bash": ".sh",
    }.get((language or "").lower(), ".txt")
    tmp = out.with_suffix(ext)
    tmp.write_text(code)
    try:
        subprocess.run(
            [freeze, str(tmp), "-o", str(out)],
            check=True,
            capture_output=True,
            timeout=60,
        )
        return out.is_file() and out.stat().st_size > 0
    except (subprocess.SubprocessError, OSError):
        return False
    finally:
        tmp.unlink(missing_ok=True)


def render_snippet(
    code: str,
    out_path: str | Path,
    *,
    title: str = "snippet",
    caption: str | None = None,
    language: str | None = None,
    filename: str | None = None,
    theme: str = "dracula",
    renderer: str = "auto",
    code_b: str | None = None,
    title_b: str | None = None,
) -> tuple[Path, str]:
    """
    Render a snippet. Returns (path, renderer_used).
    renderer: auto|pillow|silicon|freeze
    """
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    if code_b is not None:
        p = render_compare_card(
            code,
            code_b,
            out_path,
            title_a=title,
            title_b=title_b or "B",
            caption=caption,
            language=language,
            theme=theme,
        )
        return p, "pillow-compare"

    order: list[str]
    if renderer == "auto":
        order = ["silicon", "freeze", "pillow"]
    else:
        order = [renderer]

    for name in order:
        if name == "silicon" and _try_silicon(code, out_path, language, theme):
            # Silicon has no caption — overlay caption via pillow re-render if needed
            if caption:
                # re-render with pillow for caption fidelity when caption present
                render_code_card(
                    code,
                    out_path,
                    title=title,
                    caption=caption,
                    language=language,
                    filename=filename,
                    theme=theme,
                )
                return out_path, "pillow"
            return out_path, "silicon"
        if name == "freeze" and _try_freeze(code, out_path, language):
            if caption:
                render_code_card(
                    code,
                    out_path,
                    title=title,
                    caption=caption,
                    language=language,
                    filename=filename,
                    theme=theme,
                )
                return out_path, "pillow"
            return out_path, "freeze"
        if name == "pillow":
            render_code_card(
                code,
                out_path,
                title=title,
                caption=caption,
                language=language,
                filename=filename,
                theme=theme,
            )
            return out_path, "pillow"

    # Final fallback
    render_code_card(
        code,
        out_path,
        title=title,
        caption=caption,
        language=language,
        filename=filename,
        theme=theme,
    )
    return out_path, "pillow"
