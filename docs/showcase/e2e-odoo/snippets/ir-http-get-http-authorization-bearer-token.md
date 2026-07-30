# get_http_authorization_bearer_token · ir_http.py:215-222

`get_http_authorization_bearer_token` in `odoo/addons/base/models/ir_http.py` — selected for: Explain the Odoo ORM model lifecycle (create/write) and HTTP request entry for a

- path: `odoo/addons/base/models/ir_http.py`
- lines: 215–222
- kind: explain

```python
        def get_http_authorization_bearer_token():
            # werkzeug<2.3 doesn't expose `authorization.token` (for bearer authentication)
            # check header directly
            header = headers.get("Authorization")
            if header and (m := re.match(r"^bearer\s+(.+)$", header, re.IGNORECASE)):
                return m.group(1)
            return None
```
