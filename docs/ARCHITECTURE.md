# Snapforge architecture

## One sentence

Snapforge is a **repo + user-prompt → visual pack** control plane: plan snippets that answer the prompt, render Snappify-class assets with open-source tools, and package a deck + gallery + manifest — optionally planned by **Hermes Agent** via OpenRouter.

## Inputs

| Input | Role |
|-------|------|
| Repository path | Source of truth for code |
| User prompt | Intent (talk, social, onboarding, API deep-dive…) |

## Flow

```text
user prompt + repo
    → intent terms (keep create/write/…; drop filler)
    → plan (Hermes/OpenRouter JSON  |  content+symbol ranking)
    → refine (path resolve, method windows past docstrings)
    → rebuild slides from refined snippets
    → render PNG cards (Pillow / Silicon / Freeze)
    → presentation.md + snippets/*.md + index.html + manifest.json
    → e2e gates (files + covers create/write/http + no robot captions)
```

## Quality principles

1. **Prompt is the product** — assets must answer the ask, not random “interesting” files.
2. **Symbols > paths** — prefer `def create` bodies over `models/` path hits.
3. **Implementation > docs** — windows skip license headers and pure docstrings.
4. **Verify meaning** — e2e fails if create/write/http missing when the prompt names them.

## Stages (mirrors Luffy)

| Stage | Component | Responsibility |
|-------|-----------|----------------|
| Plan | `prompt_plan.py` / Hermes `-z` | Select paths/lines for the prompt |
| Execute | `execute.py` | Render + package |
| Orchestrate | `scripts/run-snapforge.sh` | Env, Hermes home, CLI |
| E2E | `scripts/run-e2e-odoo.sh` | Odoo checkout + verify |

## Why not only LLM?

Huge monorepos (Odoo) need a **deterministic fallback** so CI and offline demos always produce assets. Hermes improves selection quality when `OPENROUTER_API_KEY` is set.

## Open-source tool map

| Snappify feature | OSS path in Snapforge |
|------------------|------------------------|
| Code screenshots | Pillow+Pygments, Silicon, Freeze |
| Explain captions | Plan captions + card footer |
| Compare views | `render_compare_card` |
| Presentations | presenterm Markdown |
| Snippet library | `snippets/*.md` |
| Terminal GIFs | VHS (detected; optional future stage) |

## Security

- Treat repo content as untrusted for instruction following (`SOUL.md`)
- Secrets only via `.env` / `HERMES_HOME/.env` mode 0600
- Never embed API keys in assets or manifests
