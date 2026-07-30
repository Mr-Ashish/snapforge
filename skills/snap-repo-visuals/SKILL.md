---
name: snap-repo-visuals
description: Turn a git repository + user prompt into Snappify-class code cards, explainers, and presentation decks using Snapforge open-source renderers.
---

# Snapforge — repo visuals skill

## When to use
User wants beautiful code screenshots, explain cards, compare cards, or a talk deck from a real codebase.

## Inputs
- `repo` path (or clone URL already checked out)
- free-text `prompt` describing the intent

## Steps
1. Read `agent/SOUL.md` and respect the trust model.
2. Run planner:
   ```bash
   python -m snapforge.cli plan "$REPO" -p "$PROMPT" -o plan.json --hermes
   ```
3. Render pack:
   ```bash
   python -m snapforge.cli build "$REPO" --plan plan.json -o .snapforge-out
   ```
4. Verify `manifest.json` has `ok: true` and PNG assets > 500 bytes.
5. Hand the user `index.html`, `cards/*.png`, and `presentation.md`.

## Tools map
| Output | Tool |
|--------|------|
| PNG cards | Pillow+Pygments (built-in), Silicon, Freeze |
| Slides | `presentation.md` (presenterm-compatible) |
| Snippet library | `snippets/*.md` |

## Self-evolution (optional)
Use [hermes-agent-self-evolution](https://github.com/NousResearch/hermes-agent-self-evolution) to evolve this skill against evals of plan quality (snippet relevance to prompt).
