"""snapforge CLI — repo + user prompt → Snappify-class visuals."""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path


def _load_dotenv() -> None:
    for p in (Path.cwd() / ".env", Path(__file__).resolve().parents[2] / ".env"):
        if not p.is_file():
            continue
        for line in p.read_text(encoding="utf-8", errors="replace").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            k, v = k.strip(), v.strip().strip('"').strip("'")
            if k and k not in os.environ:
                os.environ[k] = v
        break


def _resolve_prompt(args: argparse.Namespace) -> str:
    if getattr(args, "prompt_file", None):
        return Path(args.prompt_file).read_text(encoding="utf-8").strip()
    if getattr(args, "prompt", None):
        return str(args.prompt).strip()
    env_p = os.environ.get("SNAPFORGE_PROMPT", "").strip()
    if env_p:
        return env_p
    return ""


def _cmd_render(args: argparse.Namespace) -> int:
    from snapforge.renderers.dispatch import render_snippet

    code = (
        Path(args.file).read_text(encoding="utf-8", errors="replace")
        if args.file
        else sys.stdin.read()
    )
    path, used = render_snippet(
        code,
        args.output,
        title=args.title or (Path(args.file).name if args.file else "snippet"),
        caption=args.caption,
        language=args.language,
        theme=args.theme,
        renderer=args.renderer,
    )
    print(json.dumps({"path": str(path), "renderer": used, "bytes": path.stat().st_size}))
    return 0


def _cmd_plan(args: argparse.Namespace) -> int:
    from snapforge.pipeline.prompt_plan import llm_plan, plan_from_user_prompt

    root = Path(args.repo).resolve()
    prompt = _resolve_prompt(args)
    if not prompt:
        print("ERROR: --prompt or --prompt-file required", file=sys.stderr)
        return 2

    plan = None
    if args.hermes:
        plan = llm_plan(
            root,
            prompt,
            theme=args.theme,
            max_snippets=args.max_snippets,
            agent_root=Path(args.agent_root) if args.agent_root else None,
            hermes_home=Path(args.hermes_home) if args.hermes_home else None,
            timeout=args.hermes_timeout,
            use_hermes=True,
        )
    if plan is None:
        plan = plan_from_user_prompt(
            root,
            prompt,
            theme=args.theme,
            max_snippets=args.max_snippets,
        )

    text = json.dumps(plan.to_dict(), indent=2)
    if args.output:
        Path(args.output).parent.mkdir(parents=True, exist_ok=True)
        Path(args.output).write_text(text, encoding="utf-8")
        print(args.output)
    else:
        print(text)
    return 0


def _cmd_build(args: argparse.Namespace) -> int:
    from snapforge.pipeline.execute import execute_plan, plan_from_dict
    from snapforge.pipeline.prompt_plan import llm_plan, plan_from_user_prompt

    root = Path(args.repo).resolve()
    if not root.is_dir():
        print(f"ERROR: repo path not found: {root}", file=sys.stderr)
        return 2

    out = Path(args.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    prompt = _resolve_prompt(args)

    if args.plan:
        plan = plan_from_dict(json.loads(Path(args.plan).read_text(encoding="utf-8")))
        if prompt and not plan.user_prompt:
            plan.user_prompt = prompt
    else:
        if not prompt:
            print(
                "ERROR: provide --prompt / --prompt-file (or --plan).",
                file=sys.stderr,
            )
            return 2
        plan = None
        if args.hermes:
            print("Planning with Hermes/OpenRouter…", file=sys.stderr)
            plan = llm_plan(
                root,
                prompt,
                theme=args.theme,
                max_snippets=args.max_snippets,
                agent_root=Path(args.agent_root) if args.agent_root else None,
                hermes_home=Path(args.hermes_home) if args.hermes_home else None,
                timeout=args.hermes_timeout,
                use_hermes=True,
            )
            if plan:
                print("LLM plan OK", file=sys.stderr)
            else:
                print("LLM plan failed → keyword planner", file=sys.stderr)
        if plan is None:
            plan = plan_from_user_prompt(
                root,
                prompt,
                theme=args.theme,
                max_snippets=args.max_snippets,
            )

    manifest = execute_plan(root, plan, out, renderer=args.renderer)
    # stamp prompt into manifest
    manifest["user_prompt"] = plan.user_prompt or prompt
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    (out / "USER_PROMPT.md").write_text(
        f"# User prompt\n\n{plan.user_prompt or prompt}\n", encoding="utf-8"
    )

    summary = {
        "ok": manifest["ok"],
        "out": str(out),
        "user_prompt": (plan.user_prompt or prompt)[:200],
        "assets": len(manifest["assets"]),
        "errors": manifest["errors"],
        "presentation": manifest.get("presentation"),
        "gallery": str(out / "index.html"),
    }
    print(json.dumps(summary, indent=2))
    return 0 if manifest["ok"] else 1


def _cmd_tools(_args: argparse.Namespace) -> int:
    from snapforge.renderers.dispatch import available_renderers

    print(json.dumps(available_renderers(), indent=2))
    return 0


def _cmd_e2e(args: argparse.Namespace) -> int:
    """Build + hard-verify pack for a repo + prompt (file + quality gates)."""
    import re

    if not _resolve_prompt(args):
        # default e2e prompt for odoo-style repos
        args.prompt = (
            "Explain the Odoo ORM model lifecycle (create/write) and HTTP request "
            "entry for a technical conference deck with code cards"
        )
    if not args.out:
        args.out = str(Path(args.repo).resolve().parent / "snapforge-e2e-out")
    args.renderer = getattr(args, "renderer", None) or "pillow"
    rc = _cmd_build(args)
    out = Path(args.out)
    manifest_path = out / "manifest.json"
    if not manifest_path.is_file():
        print(json.dumps({"e2e": "FAIL", "reason": "no manifest"}))
        return 1
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    assets = manifest.get("assets") or []
    plan = manifest.get("plan") or {}
    prompt = (
        manifest.get("user_prompt")
        or plan.get("user_prompt")
        or _resolve_prompt(args)
        or ""
    ).lower()
    # Join all snippet code for quality gates
    codes = []
    captions = []
    sources = []
    for sn in plan.get("snippets") or []:
        codes.append(sn.get("code") or "")
        captions.append(sn.get("caption") or "")
        sources.append(sn.get("path") or "")
    blob = "\n".join(codes)
    cap_blob = "\n".join(captions)

    def _has_def(name: str) -> bool:
        import re

        return bool(re.search(rf"^\s*def\s+{name}\b", blob, re.M))

    quality = {
        "has_assets": len(assets) >= 3,
        "has_presentation": (out / "presentation.md").is_file()
        and (out / "presentation.md").stat().st_size > 100,
        "has_gallery": (out / "index.html").is_file(),
        "has_user_prompt": (out / "USER_PROMPT.md").is_file(),
        "has_plan": (out / "plan.json").is_file(),
        "pngs_nonzero": all(
            (out / a["path"]).is_file() and (out / a["path"]).stat().st_size > 500
            for a in assets
        ),
        "ok_flag": bool(manifest.get("ok")),
        "prompt_recorded": bool(prompt),
        "no_robot_captions": "answers «" not in cap_blob.lower(),
        "no_empty_errors": not (manifest.get("errors") or []),
    }
    # Prompt-conditioned relevance
    if "create" in prompt:
        quality["covers_create"] = _has_def("create")
    if "write" in prompt:
        quality["covers_write"] = _has_def("write")
    if "http" in prompt:
        quality["covers_http"] = any(
            "http" in (s or "").lower() for s in sources
        ) or bool(re.search(r"dispatch|route|_match|_serve", blob, re.I))

    # Avoid obvious noise paths dominating when ORM/http asked
    if "orm" in prompt or "create" in prompt:
        quality["not_all_noise"] = (
            not all(
                "paperformat" in (s or "").lower() or "test_" in (s or "").lower()
                for s in sources
            )
            if sources
            else False
        )

    ok = all(quality.values())
    print(
        json.dumps(
            {
                "e2e": "PASS" if ok else "FAIL",
                "checks": quality,
                "asset_count": len(assets),
                "sources": sources,
                "out": str(out),
            },
            indent=2,
        )
    )
    return 0 if ok else 1


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="snapforge",
        description="Turn any git repo + a user prompt into Snappify-class visuals "
        "(Hermes Agent + open-source renderers).",
    )
    p.add_argument("--version", action="version", version="snapforge 0.1.0")
    sub = p.add_subparsers(dest="cmd", required=True)

    r = sub.add_parser("render", help="Render one snippet/file → PNG")
    r.add_argument("-f", "--file")
    r.add_argument("-o", "--output", required=True)
    r.add_argument("--title")
    r.add_argument("--caption")
    r.add_argument("--language")
    r.add_argument("--theme", default="dracula")
    r.add_argument("--renderer", default="auto", choices=["auto", "pillow", "silicon", "freeze"])
    r.set_defaults(func=_cmd_render)

    pl = sub.add_parser("plan", help="Plan snippets from repo + user prompt (JSON)")
    pl.add_argument("repo", help="Path to repo root")
    pl.add_argument("-p", "--prompt", help="User intent prompt")
    pl.add_argument("--prompt-file", help="Read prompt from file")
    pl.add_argument("-o", "--output")
    pl.add_argument("--theme", default="dracula")
    pl.add_argument("--max-snippets", type=int, default=8)
    pl.add_argument("--hermes", action="store_true", help="Plan via Hermes/OpenRouter")
    pl.add_argument("--agent-root")
    pl.add_argument("--hermes-home")
    pl.add_argument("--hermes-timeout", type=int, default=300)
    pl.set_defaults(func=_cmd_plan)

    b = sub.add_parser("build", help="Plan + render full visual pack")
    b.add_argument("repo", help="Path to repo root")
    b.add_argument("-p", "--prompt", help="User intent prompt")
    b.add_argument("--prompt-file")
    b.add_argument("-o", "--out", default=".snapforge-out")
    b.add_argument("--plan", help="Existing plan.json (skips planning)")
    b.add_argument("--theme", default="dracula")
    b.add_argument("--max-snippets", type=int, default=8)
    b.add_argument("--renderer", default="auto", choices=["auto", "pillow", "silicon", "freeze"])
    b.add_argument("--hermes", action="store_true")
    b.add_argument("--agent-root")
    b.add_argument("--hermes-home")
    b.add_argument("--hermes-timeout", type=int, default=300)
    b.set_defaults(func=_cmd_build)

    t = sub.add_parser("tools", help="List available renderers")
    t.set_defaults(func=_cmd_tools)

    e = sub.add_parser("e2e", help="Build + verify (exit 0 only if checks pass)")
    e.add_argument("repo", help="Path to repo root")
    e.add_argument("-p", "--prompt")
    e.add_argument("--prompt-file")
    e.add_argument("-o", "--out", default=None)
    e.add_argument("--theme", default="dracula")
    e.add_argument("--max-snippets", type=int, default=6)
    e.add_argument("--renderer", default="pillow")
    e.add_argument("--hermes", action="store_true")
    e.add_argument("--plan")
    e.add_argument("--agent-root")
    e.add_argument("--hermes-home")
    e.add_argument("--hermes-timeout", type=int, default=300)
    e.set_defaults(func=_cmd_e2e)

    return p


def main(argv: list[str] | None = None) -> None:
    _load_dotenv()
    parser = build_parser()
    args = parser.parse_args(argv)
    raise SystemExit(args.func(args))


if __name__ == "__main__":
    main()
