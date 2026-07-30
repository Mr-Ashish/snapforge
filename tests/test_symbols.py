from snapforge.pipeline.symbols import (
    extract_intent_terms,
    pick_best_window,
    caption_for,
)


def test_create_not_stopworded():
    terms = extract_intent_terms(
        "Explain the Odoo ORM model lifecycle (create/write) and HTTP request entry"
    )
    assert "create" in terms
    assert "write" in terms
    assert "http" in terms or "odoo" in terms


def test_pick_create_over_header():
    lines = [
        "# Part of Odoo. See LICENSE",
        '"""Module docstring only."""',
        "import os",
        "",
        "class Model:",
        "    def helper(self):",
        "        return 1",
        "",
        "    def create(self, vals):",
        '        """Create records."""',
        "        self.check(vals)",
        "        return self.browse([1])",
        "",
        "    def write(self, vals):",
        "        self._write(vals)",
        "        return True",
    ]
    start, end, name = pick_best_window(lines, ["create", "write", "orm"], rel_path="odoo/orm/models.py")
    assert name == "create"
    chunk = "\n".join(lines[start - 1 : end])
    assert "def create" in chunk
    assert "self.check" in chunk or "browse" in chunk


def test_caption_not_robotic():
    lines = ["def create(self, vals):", '    """Make a row."""', "    return 1"]
    cap = caption_for("create", "odoo/orm/models.py", lines, 1, 3, "ORM create")
    assert "Answers «" not in cap
    assert "create" in cap
