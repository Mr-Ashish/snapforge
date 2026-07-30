# E2E showcase — Odoo + user prompt

**Repo:** local checkout of [odoo/odoo](https://github.com/odoo/odoo)

**Prompt:**

> Explain the Odoo ORM model lifecycle (create/write) and HTTP request entry for a technical conference deck with code cards

## Quality gates (all PASS)

| Gate | Meaning |
|------|---------|
| `covers_create` / `covers_write` | Real `def create` / `def write` bodies |
| `covers_http` | HTTP entry surface |
| `no_robot_captions` | Teaching captions |
| artifacts | PNG + deck + gallery non-empty |

```bash
python -m snapforge.cli e2e /path/to/odoo -p "…" -o docs/showcase/e2e-odoo
```
