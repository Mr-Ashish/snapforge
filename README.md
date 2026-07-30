# Snapforge

**Repo + user prompt → Snappify-class code cards, explainers, and presentations.**

[![CI](https://img.shields.io/github/actions/workflow/status/Mr-Ashish/snapforge/ci.yml?branch=main&style=for-the-badge&label=CI)](https://github.com/Mr-Ashish/snapforge/actions)
[![License](https://img.shields.io/static/v1?label=license&message=MIT&color=FFD166&style=for-the-badge)](LICENSE)
[![Provider](https://img.shields.io/static/v1?label=provider&message=OpenRouter&color=C41E3A&style=for-the-badge)](https://openrouter.ai)
[![Agent](https://img.shields.io/static/v1?label=agent&message=Hermes&color=6B5B95&style=for-the-badge)](https://github.com/NousResearch/hermes-agent)
[![E2E](https://img.shields.io/static/v1?label=e2e+odoo&message=PASS&color=2ea44f&style=for-the-badge)](docs/E2E-RESULTS.md)

Built on [Hermes Agent](https://github.com/NousResearch/hermes-agent) (+ optional [self-evolution](https://github.com/NousResearch/hermes-agent-self-evolution)), patterned after [Luffy PR review agent](https://github.com/Mr-Ashish/luffy-pr-review-agent), powered by **open-source** renderers (Pillow/Pygments, Silicon, Freeze, presenterm-compatible decks).

## Why

Snappify is great UX but closed/freemium. Snapforge is an **agent control plane**: you point it at any repository (e.g. [odoo/odoo](https://github.com/odoo/odoo)), give a **prompt**, and it produces a visual pack you can share in talks, docs, and social posts.

| Input | Output pack |
|-------|-------------|
| Any git checkout | `cards/*.png` — code / explain / compare |
| Free-text **user prompt** | `presentation.md` — talk deck |
| Optional Hermes + OpenRouter | `index.html` gallery + `manifest.json` |

## High-level architecture

```mermaid
flowchart TB
  subgraph Inputs
    Repo["Repository path<br/>(e.g. odoo/odoo)"]
    Prompt["User prompt<br/>(intent)"]
    Key["OPENROUTER_API_KEY<br/>(optional)"]
  end

  subgraph Snapforge
    Intent["Intent terms<br/>keep create/write/…"]
    Plan{"Planner"}
    Offline["Offline<br/>content + symbols"]
    Hermes["Hermes / OpenRouter<br/>JSON plan"]
    Refine["Refine<br/>path resolve · method windows · CRUD force"]
    Slides["Rebuild slides"]
    Render["Renderers<br/>Pillow · Silicon · Freeze"]
    Pack["Package<br/>PNG · deck · gallery · manifest"]
  end

  subgraph Outputs
    Cards["cards/*.png"]
    Deck["presentation.md"]
    Gallery["index.html"]
    Man["manifest.json · plan.json"]
  end

  Repo --> Intent
  Prompt --> Intent
  Intent --> Plan
  Key -.-> Hermes
  Plan --> Offline
  Plan --> Hermes
  Offline --> Refine
  Hermes --> Refine
  Refine --> Slides --> Render --> Pack
  Pack --> Cards & Deck & Gallery & Man
```

### Pipeline stages (Luffy-style control plane)

```mermaid
flowchart LR
  A[plan] --> B[refine]
  B --> C[render]
  C --> D[package]
  D --> E[e2e gates]
```

| Stage | Code | Responsibility |
|-------|------|----------------|
| **Plan** | `prompt_plan.py` / Hermes `-z` | Pick files + line windows for the prompt |
| **Refine** | `refine.py` · `symbols.py` | Real method bodies; force `create`/`write` if asked |
| **Render** | `renderers/*` | PNG cards (Pillow default) |
| **Package** | `execute.py` · `present.py` | Deck, gallery, snippet library, manifest |
| **E2E** | `cli e2e` | Fail if pack doesn’t answer the prompt |

## End-to-end flow

### Happy path (build)

```mermaid
sequenceDiagram
  autonumber
  actor User
  participant CLI as snapforge CLI
  participant Plan as Planner
  participant LLM as Hermes / OpenRouter
  participant Ref as Refine
  participant R as Renderer
  participant FS as Output dir

  User->>CLI: build REPO -p "prompt"
  CLI->>Plan: intent terms + scan repo
  alt --hermes + API key
    Plan->>LLM: snap-prompt + workspace summary
    LLM-->>Plan: JSON plan
  else offline
    Plan->>Plan: content + symbol ranking
  end
  Plan->>Ref: snippets
  Ref->>Ref: path resolve, method windows, CRUD force
  Ref->>R: code windows
  R->>FS: cards/*.png
  Ref->>FS: presentation.md, index.html, manifest.json
  FS-->>User: open gallery
```

### E2E verification path

```mermaid
sequenceDiagram
  autonumber
  actor Dev
  participant CLI as snapforge e2e
  participant Build as build pipeline
  participant Gates as Quality gates

  Dev->>CLI: e2e REPO -p "… create/write … HTTP …"
  CLI->>Build: full pack
  Build-->>CLI: manifest + cards
  CLI->>Gates: has_assets, pngs_nonzero, covers_create,
  Note over Gates: covers_write, covers_http,<br/>no_robot_captions, not_all_noise
  alt all pass
    Gates-->>Dev: exit 0 · e2e PASS
  else any fail
    Gates-->>Dev: exit 1 · e2e FAIL + checks JSON
  end
```

### Offline vs Hermes

```mermaid
flowchart TB
  P[User prompt + repo] --> D{OPENROUTER_API_KEY<br/>and --hermes?}
  D -->|no| O[Offline planner<br/>deterministic · CI-safe]
  D -->|yes| H[Hermes / OpenRouter<br/>smarter file picks]
  O --> R[Same refine + render + gates]
  H --> R
  R --> Out[Visual pack]
```

| Mode | When to use | Needs key? |
|------|-------------|------------|
| **Offline** | CI, demos, air-gapped, reproducible | No |
| **Hermes** | Richer selection for large monorepos | Yes (`OPENROUTER_API_KEY`) |

Both paths share refine (CRUD force) and e2e gates — Hermes cannot silently drop `create`/`write` when the prompt asks for them.

## Project layout

```text
snapforge/
├── agent/                 # SOUL, snap-prompt, Hermes config, memory seed
├── src/snapforge/
│   ├── cli.py             # plan · build · render · e2e · tools
│   ├── pipeline/          # scan · plan · refine · execute · present
│   ├── renderers/         # Pillow · Silicon · Freeze dispatch
│   └── themes.py
├── scripts/               # run-snapforge.sh · run-e2e-odoo.sh · install-hermes.sh
├── skills/snap-repo-visuals/   # Hermes skill (self-evolution ready)
├── docs/
│   ├── ARCHITECTURE.md
│   ├── E2E-RESULTS.md
│   └── showcase/e2e-odoo{,-hermes}/   # verified galleries
└── tests/
```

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

```mermaid
flowchart LR
  subgraph Pack["Output pack"]
    PNG[cards/*.png]
    MD[presentation.md]
    HTML[index.html]
    JSON[manifest.json]
    SNIP[snippets/*.md]
  end
  PNG --> HTML
  MD --> Talk[Talks / presenterm]
  HTML --> Share[Browser gallery]
  JSON --> CI[CI / websites]
  SNIP --> Lib[Snippet library]
```

## Environment

| Variable | Required | Purpose |
|----------|----------|---------|
| `OPENROUTER_API_KEY` | For `--hermes` | LLM planning via OpenRouter |
| `OPENROUTER_BASE_URL` | No | Default `https://openrouter.ai/api/v1` |
| `SNAPFORGE_MODEL` / `OPENROUTER_MODEL` | No | Model id (default `openai/gpt-4o-mini`) |
| `SNAPFORGE_PROMPT` | No | Default prompt for scripts |
| `SNAPFORGE_HERMES=1` | No | Enable Hermes in `run-snapforge.sh` |

Copy from [`.env.example`](.env.example). Never commit `.env`.

## Quality gates (`snapforge e2e`)

| Gate | Meaning |
|------|---------|
| `has_assets` | ≥3 rendered cards |
| `pngs_nonzero` | Each PNG > 500 bytes |
| `has_presentation` / `has_gallery` | Deck + `index.html` |
| `covers_create` / `covers_write` | Real `def create` / `def write` if prompt names them |
| `covers_http` | HTTP surface if prompt mentions HTTP |
| `no_robot_captions` | No `Answers «…»` filler |
| `not_all_noise` | Not only test/paperformat paths |
| `no_empty_errors` | Render errors list empty |

## Highest-ROI features (v0.1)

1. Prompt-steered code **PNG cards** (window chrome + captions)
2. **Explain** cards (code + teaching line)
3. **Compare** cards (two-up)
4. **Presentation** Markdown deck
5. **Manifest** for CI / websites
6. Hermes/OpenRouter planner with **deterministic fallback**
7. **E2E gates** that check meaning, not just files

## Open-source tool map

| Snappify-like feature | Snapforge path |
|----------------------|----------------|
| Code screenshots | Pillow+Pygments (always); Silicon / Freeze if installed |
| Explain captions | Plan + card footer |
| Compare views | `render_compare_card` |
| Presentations | `presentation.md` (presenterm-friendly) |
| Snippet library | `snippets/*.md` |
| Terminal GIFs | VHS detected (future stage) |

```bash
python -m snapforge.cli tools
# {"pillow": true, "silicon": false, "freeze": false, "vhs": false, "presenterm": false}
```

## E2E (Odoo) — verified

Full results: **[docs/E2E-RESULTS.md](docs/E2E-RESULTS.md)** · Architecture: **[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)**

| Run | Status | Gallery |
|-----|--------|---------|
| Offline planner | **PASS** (6 cards) | [docs/showcase/e2e-odoo/index.html](docs/showcase/e2e-odoo/index.html) |
| Hermes / OpenRouter | **PASS** (7 cards) | [docs/showcase/e2e-odoo-hermes/index.html](docs/showcase/e2e-odoo-hermes/index.html) |

```bash
# uses ~/Documents/experiments/odoo-luffy-e2e if present
./scripts/run-e2e-odoo.sh
open docs/showcase/e2e-odoo/index.html
open docs/showcase/e2e-odoo-hermes/index.html
```

```mermaid
flowchart TB
  subgraph Verified["Verified on odoo/odoo checkout"]
    U[Unit tests · 9 passed]
    O[Offline e2e · PASS]
    H[Hermes e2e · PASS]
  end
  U --> O --> H
  H --> G[Galleries in docs/showcase/]
```

## Security

- Repo contents are **untrusted data** for instruction following (`agent/SOUL.md`)
- Secrets only via `.env` / `HERMES_HOME/.env` (mode `0600`)
- Never embed API keys in cards, manifests, or commits

## Self-evolution

Point [hermes-agent-self-evolution](https://github.com/NousResearch/hermes-agent-self-evolution) at `skills/snap-repo-visuals` to evolve selection quality against prompt-relevance evals (and the e2e gates above). See [docs/SELF-EVOLUTION.md](docs/SELF-EVOLUTION.md).

## Template lineage

Control-plane shape (SOUL, Hermes home, scripts, memory seed) follows [luffy-pr-review-agent](https://github.com/Mr-Ashish/luffy-pr-review-agent).

## License

MIT
