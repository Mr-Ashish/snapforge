# E2E results — Snapforge × Odoo

**Last run:** 2026-07-31  
**Host:** local macOS · `~/Documents/experiments/snapforge`  
**Target repo:** `~/Documents/experiments/odoo-luffy-e2e` (Odoo checkout)  
**Command suite:** unit tests + offline e2e + Hermes/OpenRouter e2e  

## User prompt (both runs)

```text
Explain the Odoo ORM model lifecycle (create/write) and HTTP request entry
for a technical conference deck with code cards
```

## Summary scoreboard

| Check | Offline | Hermes |
|-------|---------|--------|
| Unit tests | **9 passed** | (shared) |
| `e2e` status | **PASS** | **PASS** |
| Asset count | 6 | 7 |
| Errors | 0 | 0 |
| `covers_create` | ✅ | ✅ |
| `covers_write` | ✅ | ✅ |
| `covers_http` | ✅ | ✅ |
| `no_robot_captions` | ✅ | ✅ |
| `not_all_noise` | ✅ | ✅ |
| PNG non-zero | ✅ | ✅ |
| Presentation + gallery | ✅ | ✅ |

## How to reproduce

```bash
cd ~/Documents/experiments/snapforge
source .venv/bin/activate
# optional: export OPENROUTER_API_KEY=…  (or use .env)

pytest -q

# Offline (deterministic planner)
python -m snapforge.cli e2e ~/Documents/experiments/odoo-luffy-e2e \
  -p "Explain the Odoo ORM model lifecycle (create/write) and HTTP request entry for a technical conference deck with code cards" \
  -o docs/showcase/e2e-odoo \
  --renderer pillow --max-snippets 6 --agent-root "$PWD"

# Hermes / OpenRouter planning
python -m snapforge.cli e2e ~/Documents/experiments/odoo-luffy-e2e \
  -p "Explain the Odoo ORM model lifecycle (create/write) and HTTP request entry for a technical conference deck with code cards" \
  -o docs/showcase/e2e-odoo-hermes \
  --renderer pillow --max-snippets 6 --hermes --agent-root "$PWD"

# Open galleries
open docs/showcase/e2e-odoo/index.html
open docs/showcase/e2e-odoo-hermes/index.html
```

Or: `./scripts/run-e2e-odoo.sh`

## Offline pack (`docs/showcase/e2e-odoo/`)

### Quality gates (raw)

```json
{
  "e2e": "PASS",
  "checks": {
    "has_assets": true,
    "has_presentation": true,
    "has_gallery": true,
    "has_user_prompt": true,
    "has_plan": true,
    "pngs_nonzero": true,
    "ok_flag": true,
    "prompt_recorded": true,
    "no_robot_captions": true,
    "no_empty_errors": true,
    "covers_create": true,
    "covers_write": true,
    "covers_http": true,
    "not_all_noise": true
  },
  "asset_count": 6,
  "sources": [
    "odoo/orm/models.py",
    "odoo/orm/fields_textual.py",
    "odoo/http.py",
    "odoo/orm/fields_numeric.py",
    "odoo/addons/base/models/ir_http.py",
    "odoo/orm/registry.py"
  ]
}
```

### Outputs

| Path | Role |
|------|------|
| [index.html](showcase/e2e-odoo/index.html) | Offline gallery (open in browser) |
| [presentation.md](showcase/e2e-odoo/presentation.md) | presenterm-compatible deck |
| [manifest.json](showcase/e2e-odoo/manifest.json) | Machine-readable pack index |
| [plan.json](showcase/e2e-odoo/plan.json) | Snippet plan + code windows |
| [USER_PROMPT.md](showcase/e2e-odoo/USER_PROMPT.md) | Prompt stamp |
| `cards/*.png` | Code / explain cards |
| `snippets/*.md` | Snippet library |

### Why these sources

| Source | Intent coverage |
|--------|-----------------|
| `odoo/orm/models.py` | ORM lifecycle — `create` / model core |
| `odoo/orm/fields_*.py` | Field write/convert helpers tied to write path |
| `odoo/http.py` | HTTP / WSGI request entry |
| `odoo/addons/base/models/ir_http.py` | Routing / auth HTTP layer |
| `odoo/orm/registry.py` | Registry (model registration lifecycle) |

## Hermes pack (`docs/showcase/e2e-odoo-hermes/`)

### Quality gates (raw)

```json
{
  "e2e": "PASS",
  "checks": {
    "has_assets": true,
    "has_presentation": true,
    "has_gallery": true,
    "has_user_prompt": true,
    "has_plan": true,
    "pngs_nonzero": true,
    "ok_flag": true,
    "prompt_recorded": true,
    "no_robot_captions": true,
    "no_empty_errors": true,
    "covers_create": true,
    "covers_write": true,
    "covers_http": true,
    "not_all_noise": true
  },
  "asset_count": 7,
  "sources": [
    "odoo/orm/models.py",
    "odoo/orm/models.py",
    "odoo/service/server.py",
    "addons/auth_signup/controllers/main.py",
    "odoo/orm/fields.py",
    "odoo/orm/registry.py",
    "odoo/orm/models.py"
  ]
}
```

### Notes

- Planner: OpenRouter via Hermes path (`--hermes`); falls back if Hermes CLI missing.
- Post-refine **CRUD coverage** still forces real `def create` / `def write` when the prompt names them — so Hermes selection cannot drop the ORM story.
- Gallery: [showcase/e2e-odoo-hermes/index.html](showcase/e2e-odoo-hermes/index.html)

### Offline card files

| Card | Source |
|------|--------|
| `models-create.png` | `odoo/orm/models.py` |
| `fields-textual-write.png` | `odoo/orm/fields_textual.py` |
| `http-serve-ir-http-fallback.png` | `odoo/http.py` |
| `fields-numeric-convert-to-write.png` | `odoo/orm/fields_numeric.py` |
| `ir-http-get-http-authorization-bearer-token.png` | `odoo/addons/base/models/ir_http.py` |
| `registry-delete.png` | `odoo/orm/registry.py` |

### Hermes card files

| Card | Source |
|------|--------|
| `snippet_1.png` … `snippet_6.png` | LLM-selected windows |
| `orm-write.png` | Forced `def write` coverage from refine |

## Architecture (e2e path)

```text
user + Odoo checkout
  → intent terms (create/write/http kept)
  → plan (offline symbols | Hermes JSON)
  → refine (path resolve, method windows, CRUD force)
  → rebuild slides
  → Pillow PNG cards + presentation.md + index.html
  → quality gates (not just file existence)
```

See also: [ARCHITECTURE.md](ARCHITECTURE.md), [SELF-EVOLUTION.md](SELF-EVOLUTION.md).

## Verification history

| When | Offline | Hermes | Notes |
|------|---------|--------|-------|
| 2026-07-31 | PASS (6) | PASS (7) | Quality gates + CRUD force; documented here |

## Opening results

```bash
open docs/showcase/e2e-odoo/index.html
open docs/showcase/e2e-odoo-hermes/index.html
open docs/E2E-RESULTS.md
```
