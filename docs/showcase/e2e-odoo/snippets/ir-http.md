# ir_http.py:136-167

Answers «Explain the Odoo ORM model lifecycle (create/write) and HTTP request entry for a» — focus: odoo, model, http

- path: `odoo/addons/base/models/ir_http.py`
- lines: 136–167
- kind: explain

```python


class IrHttp(models.AbstractModel):
    _name = 'ir.http'
    _description = "HTTP Routing"

    @classmethod
    def _slugify_one(cls, value: str, max_length: int = None) -> str:
        """ Transform a string to a slug that can be used in a url path.
            This method will first try to do the job with python-slugify if present.
            Otherwise, every character that is not a word character will be replaced
            by a dash '-', collapsing duplicates and removing boundary dashes.
            Example: ^h☺e$#!l(%l}o 你好& becomes h-e-l-l-o-你好
        """
        if slugify_lib:
            # There are 2 different libraries only python-slugify is supported
            try:
                return slugify_lib.slugify(value, max_length=max_length)
            except TypeError:
                pass
        uni = unicodedata.normalize('NFKD', value)

        # Strip combining marks (so accents like 'é' become 'e' instead of 'e-')
        cleaned = ''.join(c for c in uni if unicodedata.category(c) != 'Mn')
        # Replace all non-word chars AND underscores with a single dash
        slug = re.sub(r'[\W_]+', '-', cleaned).strip('-').lower()
        slugified_str = unicodedata.normalize('NFC', slug)
        return slugified_str[:max_length]

    @classmethod
    def _slugify(cls, value: str, max_length: int = None, path: bool = False) -> str:
        if not path:
```
