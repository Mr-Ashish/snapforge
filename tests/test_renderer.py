from pathlib import Path

from snapforge.renderers.pillow_renderer import render_code_card, render_compare_card
from snapforge.renderers.dispatch import available_renderers, render_snippet


def test_render_code_card(tmp_path: Path):
    code = 'def hello(name: str) -> str:\n    return f"hi {name}"\n'
    out = tmp_path / "hello.png"
    path = render_code_card(code, out, title="hello.py", caption="Greeting helper", language="python")
    assert path.is_file()
    assert path.stat().st_size > 500


def test_render_compare(tmp_path: Path):
    a = "def a():\n    return 1\n"
    b = "def b():\n    return 2\n"
    out = tmp_path / "cmp.png"
    path = render_compare_card(a, b, out, title_a="a.py", title_b="b.py", caption="compare")
    assert path.stat().st_size > 500


def test_dispatch_pillow(tmp_path: Path):
    out = tmp_path / "x.png"
    path, used = render_snippet("print(1)\n", out, title="x.py", language="python", renderer="pillow")
    assert used == "pillow"
    assert path.stat().st_size > 200
    assert available_renderers()["pillow"] is True
