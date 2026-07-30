# E2E showcase — Odoo (offline planner)

**Status:** PASS (all quality gates)  
**Full report:** [../../E2E-RESULTS.md](../../E2E-RESULTS.md)

## Prompt

> Explain the Odoo ORM model lifecycle (create/write) and HTTP request entry for a technical conference deck with code cards

## Open the gallery

```bash
open index.html
```

## Artifacts

| File | Description |
|------|-------------|
| `index.html` | Visual gallery of PNG cards |
| `cards/*.png` | Code / explain cards |
| `presentation.md` | Slide deck |
| `plan.json` / `manifest.json` | Plan + machine index |
| `USER_PROMPT.md` | Prompt used for this run |
| `snippets/*.md` | Snippet library |

## Sources selected

- `odoo/orm/models.py`
- `odoo/orm/fields_textual.py`
- `odoo/http.py`
- `odoo/orm/fields_numeric.py`
- `odoo/addons/base/models/ir_http.py`
- `odoo/orm/registry.py`
