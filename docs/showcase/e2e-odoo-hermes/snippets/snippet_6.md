# delete · registry.py:296-302

`delete` in `odoo/orm/registry.py` — Delete the registry linked to a given database.

- path: `odoo/orm/registry.py`
- lines: 296–302
- kind: explain

```python
    def delete(cls, db_name: str) -> None:
        """ Delete the registry linked to a given database. """
        if db_name in cls.registries:  # pylint: disable=unsupported-membership-test
            del cls.registries[db_name]  # pylint: disable=unsupported-delete-operation

    @classmethod
    @locked
```
