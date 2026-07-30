# Snapforge memory

## Preferences
- Default theme: dracula
- Prefer pure-Python Pillow+Pygments renderer unless silicon/freeze present
- Huge monorepos → vertical slice (entry + core domain + one usage example)

## Lessons
- Odoo: start with `odoo/orm/models.py`, `odoo/http.py`, `odoo/modules/loading.py`, `odoo-bin` / CLI
- Always verify rendered PNG files are non-empty before declaring success
- Keep snippets under ~40 lines for social-card readability
