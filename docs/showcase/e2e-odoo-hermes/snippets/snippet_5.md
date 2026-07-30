# create · fields.py:1491-1500

`create` in `odoo/orm/fields.py` — Write the value of ``self`` on the given records, which have just

- path: `odoo/orm/fields.py`
- lines: 1491–1500
- kind: explain

```python
    def create(self, record_values: Collection[tuple[BaseModel, typing.Any]]) -> None:
        """ Write the value of ``self`` on the given records, which have just
        been created.

        :param record_values: a list of pairs ``(record, value)``, where
            ``value`` is in the format of method :meth:`BaseModel.write`
        """
        for record, value in record_values:
            self.write(record, value)
```
