# E2E showcase — Odoo + user prompt

**Repo:** local checkout of [odoo/odoo](https://github.com/odoo/odoo)

**Prompt:**

> Explain the Odoo ORM model lifecycle (create/write) and HTTP request entry for a technical conference deck with code cards

## Quality gates (all PASS)

| Gate | Meaning |
|------|---------|
| `covers_create` | Pack includes a real `def create` body |
| `covers_write` | Pack includes a real `def write` body |
| `covers_http` | HTTP surface present (`http.py` / dispatch) |
| `no_robot_captions` | Teaching captions, not `Answers «…»` |
| `not_all_noise` | Not only test/paperformat paths |
| PNG / deck / gallery | Non-empty artifacts |

## Typical sources (offline planner)

- `odoo/orm/models.py` — create / write lifecycle
- `odoo/http.py` + `ir_http.py` — request entry
- `odoo/orm/registry.py` — registry

```bash
./scripts/run-e2e-odoo.sh
# or
python -m snapforge.cli e2e /path/to/odoo -p "…" -o docs/showcase/e2e-odoo
```
