# Snapforge

**Repo + user prompt → Snappify-class code cards, explainers, and presentations.**

Built on [Hermes Agent](https://github.com/NousResearch/hermes-agent) (+ optional [self-evolution](https://github.com/NousResearch/hermes-agent-self-evolution)), patterned after [Luffy PR review agent](https://github.com/Mr-Ashish/luffy-pr-review-agent), powered by **open-source** renderers (Pillow/Pygments, Silicon, Freeze, presenterm-compatible decks).

## Why

Snappify is great UX but closed/freemium. Snapforge is an **agent control plane**: you point it at any repository (e.g. [odoo/odoo](https://github.com/odoo/odoo)), give a **prompt**, and it produces a visual pack you can share in talks, docs, and social posts.

## Quick start

```bash
# install
cd snapforge
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"

# copy key (OpenRouter) for Hermes/LLM planning
cp .env.example .env   # set OPENROUTER_API_KEY

# build a pack (offline planner works without a key)
python -m snapforge.cli build /path/to/odoo \
  -p "Explain Odoo ORM create/write and HTTP entry for a conference deck" \
  -o .snapforge-out

open .snapforge-out/index.html
```

### With Hermes / OpenRouter planning

```bash
# optional: install Hermes CLI
./scripts/install-hermes.sh

python -m snapforge.cli build /path/to/odoo \
  -p "Social cards: module loading pipeline" \
  -o .snapforge-out \
  --hermes
```

### Orchestrator script

```bash
./scripts/run-snapforge.sh \
  -r /path/to/odoo \
  -p "Onboarding deck: registry and fields" \
  -o .snapforge-out \
  --hermes
```

## CLI

| Command | Purpose |
|---------|---------|
| `snapforge plan REPO -p "…"` | JSON plan of snippets/slides |
| `snapforge build REPO -p "…"` | Plan + render full pack |
| `snapforge render -f file.py -o out.png` | One-off card |
| `snapforge tools` | Which renderers are installed |
| `snapforge e2e REPO -p "…"` | Build + hard verification |

## Outputs

```text
.snapforge-out/
  cards/*.png          # code / explain / compare cards
  presentation.md      # presenterm-friendly deck
  snippets/*.md        # snippet library
  index.html           # offline gallery
  plan.json
  manifest.json
  USER_PROMPT.md
```

## Highest-ROI features (v0.1)

1. Prompt-steered code **PNG cards** (window chrome + captions)
2. **Explain** cards (code + teaching line)
3. **Compare** cards (two-up)
4. **Presentation** Markdown deck
5. **Manifest** for CI / websites
6. Hermes/OpenRouter planner with **deterministic fallback**

## Architecture

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

```text
user prompt + repo
  → Hermes JSON plan | keyword planner
  → open-source renderers
  → gallery + deck + manifest
```

## E2E (Odoo) — verified

Full results: **[docs/E2E-RESULTS.md](docs/E2E-RESULTS.md)**

| Run | Status | Gallery |
|-----|--------|---------|
| Offline planner | **PASS** (6 cards) | [docs/showcase/e2e-odoo/index.html](docs/showcase/e2e-odoo/index.html) |
| Hermes / OpenRouter | **PASS** (7 cards) | [docs/showcase/e2e-odoo-hermes/index.html](docs/showcase/e2e-odoo-hermes/index.html) |

Gates include `covers_create`, `covers_write`, `covers_http`, non-empty PNGs, presentation, and non-robot captions.

```bash
# uses ~/Documents/experiments/odoo-luffy-e2e if present
./scripts/run-e2e-odoo.sh
open docs/showcase/e2e-odoo/index.html
```

## Self-evolution

Point [hermes-agent-self-evolution](https://github.com/NousResearch/hermes-agent-self-evolution) at `skills/snap-repo-visuals` to evolve selection quality against prompt relevance evals.

## Template lineage

Control-plane shape (SOUL, Hermes home, scripts, memory seed) follows [luffy-pr-review-agent](https://github.com/Mr-Ashish/luffy-pr-review-agent).

## License

MIT
