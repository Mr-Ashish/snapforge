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

## Examples

All examples assume:

```bash
cd snapforge
source .venv/bin/activate
export PYTHONPATH=src   # if not installed editable
```

### 1. Conference talk deck (Odoo ORM + HTTP)

Turn a monorepo slice into a presenterm deck + PNG cards for a talk.

```bash
python -m snapforge.cli build /path/to/odoo \
  -p "Explain the Odoo ORM model lifecycle (create/write) and HTTP request entry for a technical conference deck with code cards" \
  -o out/odoo-talk \
  --theme dracula \
  --max-snippets 6

open out/odoo-talk/index.html
# slides: out/odoo-talk/presentation.md
# cards:  out/odoo-talk/cards/*.png
```

**Live showcase from this prompt:**

| Pack | Gallery |
|------|---------|
| Offline planner | [docs/showcase/e2e-odoo/index.html](docs/showcase/e2e-odoo/index.html) |
| Hermes planner | [docs/showcase/e2e-odoo-hermes/index.html](docs/showcase/e2e-odoo-hermes/index.html) |

Sample cards (offline run):

| Card | Source |
|------|--------|
| ![create](docs/showcase/e2e-odoo/cards/models-create.png) | `odoo/orm/models.py` — `create` |
| ![http](docs/showcase/e2e-odoo/cards/http-serve-ir-http-fallback.png) | `odoo/http.py` — request entry |

### 2. Social / LinkedIn code cards

Short, high-signal visuals for a post (no Hermes required).

```bash
python -m snapforge.cli build /path/to/your-repo \
  -p "Social cards: public API client auth and retry loop" \
  -o out/social \
  --theme monokai \
  --max-snippets 4

# share out/social/cards/*.png
ls -la out/social/cards/
```

### 3. Plan only (inspect selection before render)

```bash
python -m snapforge.cli plan /path/to/odoo \
  -p "Module loading and registry for onboarding docs" \
  -o plan.json \
  --max-snippets 5

cat plan.json | head -80
```

Then render that plan:

```bash
python -m snapforge.cli build /path/to/odoo \
  --plan plan.json \
  -o out/from-plan
```

### 4. One-off card from a single file

```bash
python -m snapforge.cli render \
  -f /path/to/odoo/odoo/orm/models.py \
  -o out/one-card.png \
  --title "models.py" \
  --caption "ORM core model surface" \
  --language python \
  --theme dracula \
  --renderer pillow
```

### 5. Hermes-planned pack (smarter file picks)

```bash
# .env must contain OPENROUTER_API_KEY
# optional: ./scripts/install-hermes.sh

python -m snapforge.cli build /path/to/odoo \
  -p "Deep dive: write() path, field convert, and registry" \
  -o out/hermes-pack \
  --hermes \
  --max-snippets 6

open out/hermes-pack/index.html
```

### 6. End-to-end verify (CI-style gates)

Fails unless create/write/http coverage and non-empty PNGs match the prompt.

```bash
python -m snapforge.cli e2e /path/to/odoo \
  -p "Explain the Odoo ORM model lifecycle (create/write) and HTTP request entry for a technical conference deck with code cards" \
  -o out/e2e \
  --renderer pillow \
  --max-snippets 6

# exit 0 only when all quality gates pass
```

### 7. Shell orchestrator (same as Luffy-style scripts)

```bash
./scripts/run-snapforge.sh \
  -r /path/to/odoo \
  -p "Onboarding deck: registry, fields, and HTTP routing" \
  -o out/onboarding

# with LLM planning:
SNAPFORGE_HERMES=1 ./scripts/run-snapforge.sh \
  -r /path/to/odoo \
  -p "Compare create vs write for a blog post" \
  -o out/compare
```

### Prompt ideas

| Goal | Example `-p` |
|------|----------------|
| Talk | `"Conference deck: request lifecycle from WSGI to controller"` |
| Onboarding | `"New hire pack: how models register and load"` |
| Social | `"3 cards: auth middleware and rate limiting"` |
| Diff story | `"Before/after: refactor of the payment webhook handler"` |
| Docs | `"README visuals for the public Python client"` |

## CLI

| Command | Purpose |
|---------|---------|
| `snapforge plan REPO -p "…"` | JSON plan of snippets/slides |
| `snapforge build REPO -p "…"` | Plan + render full pack |
| `snapforge render -f file.py -o out.png` | One-off card |
| `snapforge tools` | Which renderers are installed |
| `snapforge e2e REPO -p "…"` | Build + hard verification |

```bash
python -m snapforge.cli tools
python -m snapforge.cli build --help
```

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
