# E2E showcase — Odoo + user prompt

**Repo:** local checkout of [odoo/odoo](https://github.com/odoo/odoo)  
**Prompt:**

> Explain the Odoo ORM model lifecycle (create/write) and HTTP request entry for a technical conference deck with code cards

## Verification

| Check | Result |
|-------|--------|
| Offline keyword planner | PASS (≥3 PNG cards) |
| OpenRouter / Hermes planner | PASS |
| `presentation.md` | present |
| `index.html` gallery | present |
| Non-zero PNGs | present |

Open `index.html` locally for the gallery.

Regenerate:

```bash
./scripts/run-e2e-odoo.sh
```
