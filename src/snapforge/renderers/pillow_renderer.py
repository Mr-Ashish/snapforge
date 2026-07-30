"""Pure-Python Carbon/ray.so-style code cards via Pygments tokens + Pillow."""

from __future__ import annotations

import textwrap
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from pygments import lex
from pygments.lexers import get_lexer_by_name, guess_lexer_for_filename, TextLexer
from pygments.token import Token
from pygments.util import ClassNotFound

from snapforge.themes import Theme, get_theme


def _font(size: int, bold: bool = False) -> ImageFont.ImageFont:
    candidates: list[str] = []
    if bold:
        candidates += [
            "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
            "/Library/Fonts/Arial Bold.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        ]
    candidates += [
        "/System/Library/Fonts/Menlo.ttc",
        "/System/Library/Fonts/Monaco.ttf",
        "/System/Library/Fonts/Supplemental/Courier New.ttf",
        "/Library/Fonts/SF-Mono-Regular.otf",
        "/System/Library/Fonts/SFNSMono.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationMono-Regular.ttf",
        "/usr/share/fonts/truetype/ubuntu/UbuntuMono-R.ttf",
    ]
    for path in candidates:
        try:
            return ImageFont.truetype(path, size=size)
        except OSError:
            continue
    return ImageFont.load_default()


def _lexer(code: str, language: str | None, filename: str | None):
    if language:
        try:
            return get_lexer_by_name(language, stripall=False)
        except ClassNotFound:
            pass
    if filename:
        try:
            return guess_lexer_for_filename(filename, code)
        except ClassNotFound:
            pass
    return TextLexer()


# Token → RGB (Dracula-ish defaults; theme accent used for keywords)
def _token_color(ttype, theme: Theme) -> tuple[int, int, int]:
    if ttype in Token.Keyword or ttype in Token.Keyword.Namespace:
        return theme.accent
    if ttype in Token.Name.Function or ttype in Token.Name.Class:
        return (139, 233, 253) if theme.name == "dracula" else theme.accent
    if ttype in Token.String or ttype in Token.Literal.String:
        return (241, 250, 140) if theme.name != "nord" else (163, 190, 140)
    if ttype in Token.Comment:
        return theme.muted
    if ttype in Token.Number or ttype in Token.Literal.Number:
        return (255, 184, 108) if theme.name == "dracula" else (208, 135, 112)
    if ttype in Token.Operator or ttype in Token.Punctuation:
        return theme.text
    if ttype in Token.Name.Builtin:
        return (139, 233, 253)
    return theme.text


def _highlight_image(
    code: str,
    *,
    language: str | None,
    filename: str | None,
    theme: Theme,
    line_numbers: bool,
    font_size: int,
) -> Image.Image:
    lexer = _lexer(code, language, filename)
    font = _font(font_size)
    lines = code.splitlines() or [""]
    # measure
    sample = "M" * 8
    try:
        bbox = font.getbbox(sample)
        char_w = max(1, (bbox[2] - bbox[0]) / 8)
        line_h = max(font_size + 6, (bbox[3] - bbox[1]) + 6)
    except Exception:
        char_w, line_h = font_size * 0.6, font_size + 6

    gutter = 0
    if line_numbers:
        gutter = int(char_w * (len(str(len(lines))) + 2)) + 12

    max_cols = max((len(ln) for ln in lines), default=40)
    max_cols = min(max(max_cols, 40), 100)
    width = int(gutter + char_w * max_cols + 24)
    height = int(line_h * len(lines) + 16)

    img = Image.new("RGBA", (width, height), theme.panel + (255,))
    draw = ImageDraw.Draw(img)

    # Lex whole file then walk with line tracking
    tokens = list(lex(code, lexer))
    x0 = gutter + 8
    y = 8
    x = x0
    line_no = 1
    if line_numbers:
        draw.text((8, y), f"{line_no:>{len(str(len(lines)))}}", fill=theme.muted + (255,), font=font)

    for ttype, value in tokens:
        color = _token_color(ttype, theme) + (255,)
        parts = value.split("\n")
        for i, part in enumerate(parts):
            if i > 0:
                line_no += 1
                y += line_h
                x = x0
                if line_numbers and line_no <= len(lines):
                    draw.text(
                        (8, y),
                        f"{line_no:>{len(str(len(lines)))}}",
                        fill=theme.muted + (255,),
                        font=font,
                    )
            if part:
                # clip extremely long lines
                if x > width - 8:
                    continue
                draw.text((x, y), part, fill=color, font=font)
                try:
                    tw = draw.textlength(part, font=font)
                except Exception:
                    tw = len(part) * char_w
                x += tw

    # gutter separator
    if line_numbers:
        draw.line((gutter, 0, gutter, height), fill=theme.border + (255,), width=1)

    return img


def render_code_card(
    code: str,
    out_path: str | Path,
    *,
    title: str = "snippet",
    caption: str | None = None,
    language: str | None = None,
    filename: str | None = None,
    theme: str | Theme = "dracula",
    line_numbers: bool = True,
    padding: int = 48,
    radius: int = 18,
    font_size: int = 15,
    max_width: int = 1200,
) -> Path:
    """Render a windowed code card PNG. Returns out_path."""
    th = theme if isinstance(theme, Theme) else get_theme(str(theme))
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    code = textwrap.dedent(code).rstrip() + "\n"
    if not code.strip():
        code = "# empty snippet\n"

    code_img = _highlight_image(
        code,
        language=language,
        filename=filename or title,
        theme=th,
        line_numbers=line_numbers,
        font_size=font_size,
    )

    if code_img.width > max_width - 2 * padding:
        scale = (max_width - 2 * padding) / code_img.width
        new_size = (max(1, int(code_img.width * scale)), max(1, int(code_img.height * scale)))
        code_img = code_img.resize(new_size, Image.Resampling.LANCZOS)

    title_font = _font(15, bold=True)
    caption_font = _font(14)
    title_h = 44
    caption_h = 0
    caption_lines: list[str] = []
    if caption:
        wrap_w = max(40, code_img.width // 8)
        caption_lines = textwrap.wrap(caption, width=wrap_w)[:4]
        caption_h = 16 + len(caption_lines) * 20 + 12

    width = code_img.width + 2 * padding
    height = padding + title_h + code_img.height + caption_h + padding

    canvas = Image.new("RGBA", (width, height), th.bg + (255,))
    draw = ImageDraw.Draw(canvas)

    panel = (
        padding // 2,
        padding // 2,
        width - padding // 2,
        height - padding // 2,
    )
    draw.rounded_rectangle(panel, radius=radius + 6, fill=th.panel + (255,))

    win_bottom = padding + title_h + code_img.height
    draw.rounded_rectangle(
        (padding, padding, width - padding, win_bottom),
        radius=radius,
        fill=th.title_bar + (255,),
    )
    draw.rounded_rectangle(
        (padding, padding, width - padding, padding + title_h),
        radius=radius,
        fill=th.title_bar + (255,),
    )
    draw.rectangle(
        (padding, padding + title_h - 12, width - padding, padding + title_h),
        fill=th.title_bar + (255,),
    )

    cx, cy = padding + 22, padding + title_h // 2
    for i, color in enumerate(th.traffic):
        r = 6
        x = cx + i * 20
        draw.ellipse((x - r, cy - r, x + r, cy + r), fill=color + (255,))

    draw.text(
        (padding + 80, padding + title_h // 2 - 8),
        title[:80],
        fill=th.muted + (255,),
        font=title_font,
    )

    draw.rectangle(
        (padding, padding + title_h, width - padding, padding + title_h + code_img.height),
        fill=th.panel + (255,),
    )
    canvas.alpha_composite(code_img, (padding, padding + title_h))

    if caption_lines:
        y0 = padding + title_h + code_img.height + 10
        for i, line in enumerate(caption_lines):
            draw.text(
                (padding + 12, y0 + i * 20),
                line,
                fill=th.text + (255,),
                font=caption_font,
            )
        draw.rectangle(
            (
                padding,
                padding + title_h + code_img.height,
                padding + 6,
                height - padding // 2,
            ),
            fill=th.accent + (255,),
        )

    brand = "snapforge"
    try:
        bw = draw.textlength(brand, font=_font(11))
    except Exception:
        bw = 60
    draw.text(
        (width - padding - int(bw) - 4, height - padding // 2 - 18),
        brand,
        fill=th.muted + (180,),
        font=_font(11),
    )

    canvas.convert("RGB").save(out_path, format="PNG", optimize=True)
    return out_path


def render_compare_card(
    code_a: str,
    code_b: str,
    out_path: str | Path,
    *,
    title_a: str = "A",
    title_b: str = "B",
    caption: str | None = None,
    language: str | None = None,
    theme: str = "dracula",
) -> Path:
    """Two-up compare card."""
    from tempfile import TemporaryDirectory

    out_path = Path(out_path)
    with TemporaryDirectory() as td:
        a = Path(td) / "a.png"
        b = Path(td) / "b.png"
        render_code_card(code_a, a, title=title_a, language=language, theme=theme, caption=None)
        render_code_card(code_b, b, title=title_b, language=language, theme=theme, caption=None)
        ia, ib = Image.open(a), Image.open(b)
        gap = 24
        pad = 32
        cap_h = 48 if caption else 16
        w = ia.width + ib.width + gap + 2 * pad
        h = max(ia.height, ib.height) + 2 * pad + cap_h
        th = get_theme(theme)
        canvas = Image.new("RGB", (w, h), th.bg)
        canvas.paste(ia, (pad, pad))
        canvas.paste(ib, (pad + ia.width + gap, pad))
        if caption:
            draw = ImageDraw.Draw(canvas)
            draw.text((pad, h - cap_h + 8), caption[:120], fill=th.text, font=_font(14))
        canvas.save(out_path, format="PNG", optimize=True)
    return out_path
