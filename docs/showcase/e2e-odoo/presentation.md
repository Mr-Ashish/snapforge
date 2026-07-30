---
title: Mr-Ashish/odoo — Snapforge deck
author: Snapforge
---

# Snapforge · Mr-Ashish/odoo

- Prompt: Explain the Odoo ORM model lifecycle (create/write) and HTTP request entry for a technical conference deck with code cards
- 6 visual cards
- Open-source renderers (Pillow / Silicon / Freeze)

---

# What we'll cover

- create · models.py:4611-4646
- write · fields_textual.py:288-323
- _serve_ir_http_fallback · http.py:2358-2376
- convert_to_write · fields_numeric.py:288-290
- get_http_authorization_bearer_token · ir_http.py:215-222
- delete · registry.py:296-302

![create · models.py:4611-4646](cards/models-create.png)

*`create` in `odoo/orm/models.py` — Create new records for the model.*

```python
    def create(self, vals_list: list[ValuesType]) -> Self:
        """Create new records for the model.

        The new records are initialized using the values from the list of dicts
        ``vals_list``, and if necessary those from :meth:`~.default_get`.

        :param vals_list:
            values for the model's fields, as a list of dictionaries::

                [{'field_name': field_value, ...}, ...]

            For backward compatibility, ``vals_list`` may be a dictionary.
            It is treated as a singleton list ``[vals]``, and a single record
            is returned.

            see :meth:`~.write` for details

        :return: the created records
        :raise AccessError: if the current user is not allowed to create records of the specified model
        :raise ValidationError: if user tries to enter invalid value for a selection field
        :raise ValueError: if a field name specified in the create values does not exist.
        :raise UserError: if a loop would be created in a hierarchy of objects a result of the operation
          (such as setting an object as its own parent)
        """
        assert isinstance(vals_list, (list, tuple))
        if not vals_list:
            return self.browse()

        self = self.browse()
        self.check_access('create')

        # check access to all user-provided fields
        field_names = OrderedSet(fname for vals in vals_list for fname in vals)
        field_names.update(
            field_name
            for context_key in self.env.context
```

---

# create · models.py:4611-4646

- `create` in `odoo/orm/models.py` — Create new records for the model.
- `odoo/orm/models.py` L4611–4646

![create · models.py:4611-4646](cards/models-create.png)

*`create` in `odoo/orm/models.py` — Create new records for the model.*

```python
    def create(self, vals_list: list[ValuesType]) -> Self:
        """Create new records for the model.

        The new records are initialized using the values from the list of dicts
        ``vals_list``, and if necessary those from :meth:`~.default_get`.

        :param vals_list:
            values for the model's fields, as a list of dictionaries::

                [{'field_name': field_value, ...}, ...]

            For backward compatibility, ``vals_list`` may be a dictionary.
            It is treated as a singleton list ``[vals]``, and a single record
            is returned.

            see :meth:`~.write` for details

        :return: the created records
        :raise AccessError: if the current user is not allowed to create records of the specified model
        :raise ValidationError: if user tries to enter invalid value for a selection field
        :raise ValueError: if a field name specified in the create values does not exist.
        :raise UserError: if a loop would be created in a hierarchy of objects a result of the operation
          (such as setting an object as its own parent)
        """
        assert isinstance(vals_list, (list, tuple))
        if not vals_list:
            return self.browse()

        self = self.browse()
        self.check_access('create')

        # check access to all user-provided fields
        field_names = OrderedSet(fname for vals in vals_list for fname in vals)
        field_names.update(
            field_name
            for context_key in self.env.context
```

---

# write · fields_textual.py:288-323

- `write` in `odoo/orm/fields_textual.py` — selected for: Explain the Odoo ORM model lifecycle (create/write) and HTTP request entry for a
- `odoo/orm/fields_textual.py` L288–323

![write · fields_textual.py:288-323](cards/fields-textual-write.png)

*`write` in `odoo/orm/fields_textual.py` — selected for: Explain the Odoo ORM model lifecycle (create/write) and HTTP request entry for a*

```python
    def write(self, records, value):
        if not self.translate or value is False or value is None:
            super().write(records, value)
            return
        cache_value = self.convert_to_cache(value, records)
        records = self._filter_not_equal(records, cache_value)
        if not records:
            return
        field_cache = self._get_cache(records.env)
        dirty_ids = records.env._field_dirty.get(self, ())

        # flush dirty None values
        dirty_records = records.filtered(lambda rec: rec.id in dirty_ids)
        if any(field_cache.get(record_id, SENTINEL) is None for record_id in dirty_records._ids):
            dirty_records.flush_recordset([self.name])

        dirty = self.store and any(records._ids)
        lang = self.translation_lang(records.env)

        # not dirty fields
        if not dirty:
            if self.compute and self.inverse and any(records._ids):
                # invalidate the values in other languages to force their recomputation
                self._update_cache(records.with_context(prefetch_langs=True), {lang: cache_value}, dirty=False)
            else:
                self._update_cache(records, cache_value, dirty=False)
            return

        # model translation
        if not callable(self.translate):
            # invalidate clean fields because them may contain fallback value
            clean_records = records.filtered(lambda rec: rec.id not in dirty_ids)
            clean_records.invalidate_recordset([self.name])
            self._update_cache(records, cache_value, dirty=True)
            if lang != 'en_US' and not records.env['res.lang']._get_data(code='en_US'):
                # if 'en_US' is not active, we always write en_US to make sure value_en is meaningful
```

---

# _serve_ir_http_fallback · http.py:2358-2376

- `_serve_ir_http_fallback` in `odoo/http.py` — Called when no controller match the request path. Delegate to
- `odoo/http.py` L2358–2376

![_serve_ir_http_fallback · http.py:2358-2376](cards/http-serve-ir-http-fallback.png)

*`_serve_ir_http_fallback` in `odoo/http.py` — Called when no controller match the request path. Delegate to*

```python
    def _serve_ir_http_fallback(self, not_found):
        """
        Called when no controller match the request path. Delegate to
        ``ir.http._serve_fallback`` to give modules the opportunity to
        find an alternative way to serve the request. In case no module
        provided a response, a generic 404 - Not Found page is returned.
        """
        self.params = self.get_http_params()
        self.registry['ir.http']._auth_method_public()
        response = self.registry['ir.http']._serve_fallback()
        if response:
            self.registry['ir.http']._post_dispatch(response)
            return response

        no_fallback = NotFound()
        no_fallback.__context__ = not_found  # During handling of {not_found}, {no_fallback} occurred:
        no_fallback.error_response = self.registry['ir.http']._handle_error(no_fallback)
        raise no_fallback
```

---

# convert_to_write · fields_numeric.py:288-290

- `convert_to_write` in `odoo/orm/fields_numeric.py` — selected for: Explain the Odoo ORM model lifecycle (create/write) and HTTP request entry for a
- `odoo/orm/fields_numeric.py` L288–290

![convert_to_write · fields_numeric.py:288-290](cards/fields-numeric-convert-to-write.png)

*`convert_to_write` in `odoo/orm/fields_numeric.py` — selected for: Explain the Odoo ORM model lifecycle (create/write) and HTTP request entry for a*

```python
    def convert_to_write(self, value, record):
        return value
```

---

# get_http_authorization_bearer_token · ir_http.py:215-222

- `get_http_authorization_bearer_token` in `odoo/addons/base/models/ir_http.py` — selected for: Explain the Odoo ORM model lifecycle (create/write) and HTTP request entry for a
- `odoo/addons/base/models/ir_http.py` L215–222

![get_http_authorization_bearer_token · ir_http.py:215-222](cards/ir-http-get-http-authorization-bearer-token.png)

*`get_http_authorization_bearer_token` in `odoo/addons/base/models/ir_http.py` — selected for: Explain the Odoo ORM model lifecycle (create/write) and HTTP request entry for a*

```python
        def get_http_authorization_bearer_token():
            # werkzeug<2.3 doesn't expose `authorization.token` (for bearer authentication)
            # check header directly
            header = headers.get("Authorization")
            if header and (m := re.match(r"^bearer\s+(.+)$", header, re.IGNORECASE)):
                return m.group(1)
            return None
```

---

# delete · registry.py:296-302

- `delete` in `odoo/orm/registry.py` — Delete the registry linked to a given database.
- `odoo/orm/registry.py` L296–302

![delete · registry.py:296-302](cards/registry-delete.png)

*`delete` in `odoo/orm/registry.py` — Delete the registry linked to a given database.*

```python
    def delete(cls, db_name: str) -> None:
        """ Delete the registry linked to a given database. """
        if db_name in cls.registries:  # pylint: disable=unsupported-membership-test
            del cls.registries[db_name]  # pylint: disable=unsupported-delete-operation

    @classmethod
    @locked
```

---

# Takeaways

- Use cards in docs, social, and talks
- Re-run with a sharper prompt for a different slice
- Enable --hermes for LLM-planned selections
