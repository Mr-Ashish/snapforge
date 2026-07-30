# dispatch · server.py:341-346

`dispatch` in `odoo/service/server.py` — selected for: Explain the Odoo ORM model lifecycle (create/write) and HTTP request entry for a

- path: `odoo/service/server.py`
- lines: 341–346
- kind: card

```python
    def dispatch(self, event):
        if isinstance(event, (FileCreatedEvent, FileModifiedEvent, FileMovedEvent)):
            if not event.is_directory:
                path = getattr(event, 'dest_path', '') or event.src_path
                self.handle_file(path)
```
