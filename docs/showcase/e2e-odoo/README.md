# E2E showcase — Odoo + user prompt

**Repo:** local checkout of [odoo/odoo](https://github.com/odoo/odoo)

**Prompt:**

> Explain the Odoo ORM model lifecycle (create/write) and HTTP request entry for a technical conference deck with code cards

## Result

- `e2e`: **PASS** (offline planner + non-empty PNGs + deck + gallery)
- Hermes/OpenRouter path also verified during development (`--hermes`)

```bash
./scripts/run-e2e-odoo.sh
```
