from pathlib import Path

from snapforge.pipeline.prompt_plan import plan_from_user_prompt, extract_json_object
from snapforge.pipeline.execute import execute_plan


def _mini_repo(tmp_path: Path) -> Path:
    root = tmp_path / "demo"
    (root / "pkg").mkdir(parents=True)
    (root / "README.md").write_text("# Demo\nORM and HTTP stuff\n", encoding="utf-8")
    (root / "pkg" / "orm.py").write_text(
        "class Model:\n    def create(self, vals):\n        return vals\n    def write(self, vals):\n        return True\n",
        encoding="utf-8",
    )
    (root / "pkg" / "http.py").write_text(
        "def dispatch(request):\n    return handle(request)\n\ndef handle(request):\n    return 200\n",
        encoding="utf-8",
    )
    (root / "pkg" / "noise_utils.py").write_text("x = 1\n" * 20, encoding="utf-8")
    return root


def test_prompt_steers_selection(tmp_path: Path):
    root = _mini_repo(tmp_path)
    plan = plan_from_user_prompt(root, "Explain ORM create and write lifecycle", max_snippets=4)
    assert plan.user_prompt
    assert plan.snippets
    paths = " ".join(s.path for s in plan.snippets)
    assert "orm" in paths
    blob = "\n".join(s.code or "" for s in plan.snippets)
    assert "def create" in blob
    assert "def write" in blob
    assert all("Answers «" not in (s.caption or "") for s in plan.snippets)


def test_execute_pack(tmp_path: Path):
    root = _mini_repo(tmp_path)
    plan = plan_from_user_prompt(root, "HTTP request entry cards", max_snippets=3)
    out = tmp_path / "out"
    manifest = execute_plan(root, plan, out, renderer="pillow")
    assert manifest["ok"]
    assert len(manifest["assets"]) >= 1
    assert (out / "presentation.md").is_file()
    assert (out / "index.html").is_file()


def test_extract_json():
    raw = 'Sure.\n```json\n{"repo": "a/b", "theme": "dracula", "snippets": [], "slides": []}\n```\n'
    data = extract_json_object(raw)
    assert data["repo"] == "a/b"
