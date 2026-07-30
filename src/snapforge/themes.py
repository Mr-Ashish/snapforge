"""Built-in visual themes (window chrome + syntax colors)."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Theme:
    name: str
    bg: tuple[int, int, int]
    panel: tuple[int, int, int]
    title_bar: tuple[int, int, int]
    text: tuple[int, int, int]
    muted: tuple[int, int, int]
    accent: tuple[int, int, int]
    border: tuple[int, int, int]
    pygments_style: str
    traffic: tuple[tuple[int, int, int], tuple[int, int, int], tuple[int, int, int]]


THEMES: dict[str, Theme] = {
    "dracula": Theme(
        name="dracula",
        bg=(40, 42, 54),
        panel=(30, 31, 41),
        title_bar=(33, 34, 44),
        text=(248, 248, 242),
        muted=(98, 114, 164),
        accent=(189, 147, 249),
        border=(68, 71, 90),
        pygments_style="dracula",
        traffic=((255, 95, 86), (255, 189, 46), (39, 201, 63)),
    ),
    "monokai": Theme(
        name="monokai",
        bg=(39, 40, 34),
        panel=(30, 31, 28),
        title_bar=(34, 35, 30),
        text=(248, 248, 242),
        muted=(117, 113, 94),
        accent=(249, 38, 114),
        border=(73, 72, 62),
        pygments_style="monokai",
        traffic=((255, 95, 86), (255, 189, 46), (39, 201, 63)),
    ),
    "github-dark": Theme(
        name="github-dark",
        bg=(13, 17, 23),
        panel=(22, 27, 34),
        title_bar=(22, 27, 34),
        text=(230, 237, 243),
        muted=(139, 148, 158),
        accent=(88, 166, 255),
        border=(48, 54, 61),
        pygments_style="github-dark",
        traffic=((255, 95, 86), (255, 189, 46), (39, 201, 63)),
    ),
    "nord": Theme(
        name="nord",
        bg=(46, 52, 64),
        panel=(59, 66, 82),
        title_bar=(67, 76, 94),
        text=(236, 239, 244),
        muted=(136, 192, 208),
        accent=(129, 161, 193),
        border=(76, 86, 106),
        pygments_style="nord",
        traffic=((191, 97, 106), (235, 203, 139), (163, 190, 140)),
    ),
}


def get_theme(name: str) -> Theme:
    key = (name or "dracula").lower().strip()
    if key not in THEMES:
        # graceful fallback
        return THEMES["dracula"]
    return THEMES[key]
