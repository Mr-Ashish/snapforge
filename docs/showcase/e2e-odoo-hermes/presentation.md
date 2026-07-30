---
title: Mr-Ashish/odoo — Snapforge deck
author: Snapforge
---

# Snapforge · Mr-Ashish/odoo

- Prompt: Explain the Odoo ORM model lifecycle (create/write) and HTTP request entry for a technical conference deck with code cards
- 7 visual cards
- Open-source renderers (Pillow / Silicon / Freeze)

---

# What we'll cover

- create · models.py:4611-4646
- create · models.py:4611-4646
- dispatch · server.py:341-346
- web_login · main.py:26-39
- create · fields.py:1491-1500
- delete · registry.py:296-302
- write · models.py:4334-4381

![create · models.py:4611-4646](cards/snippet_1.png)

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

![create · models.py:4611-4646](cards/snippet_1.png)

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

![create · models.py:4611-4646](cards/snippet_2.png)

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

# dispatch · server.py:341-346

- `dispatch` in `odoo/service/server.py` — selected for: Explain the Odoo ORM model lifecycle (create/write) and HTTP request entry for a
- `odoo/service/server.py` L341–346

![dispatch · server.py:341-346](cards/snippet_3.png)

*`dispatch` in `odoo/service/server.py` — selected for: Explain the Odoo ORM model lifecycle (create/write) and HTTP request entry for a*

```python
    def dispatch(self, event):
        if isinstance(event, (FileCreatedEvent, FileModifiedEvent, FileMovedEvent)):
            if not event.is_directory:
                path = getattr(event, 'dest_path', '') or event.src_path
                self.handle_file(path)
```

---

# web_login · main.py:26-39

- `web_login` in `addons/auth_signup/controllers/main.py` — selected for: Explain the Odoo ORM model lifecycle (create/write) and HTTP request entry for a
- `addons/auth_signup/controllers/main.py` L26–39

![web_login · main.py:26-39](cards/snippet_4.png)

*`web_login` in `addons/auth_signup/controllers/main.py` — selected for: Explain the Odoo ORM model lifecycle (create/write) and HTTP request entry for a*

```python
    def web_login(self, *args, **kw):
        ensure_db()
        response = super().web_login(*args, **kw)
        response.qcontext.update(self.get_auth_signup_config())
        if request.session.uid:
            if request.httprequest.method == 'GET' and request.params.get('redirect'):
                # Redirect if already logged in and redirect param is present
                return request.redirect(request.params.get('redirect'))
            # Add message for non-internal user account without redirect if account was just created
            if response.location == '/web/login_successful' and kw.get('confirm_password'):
                return request.redirect_query('/web/login_successful', query={'account_created': True})
        return response

    @http.route('/web/signup', type='http', auth='public', website=True, sitemap=False, captcha='signup', list_as_website_content=_lt("Sign Up"))
```

---

# create · fields.py:1491-1500

- `create` in `odoo/orm/fields.py` — Write the value of ``self`` on the given records, which have just
- `odoo/orm/fields.py` L1491–1500

![create · fields.py:1491-1500](cards/snippet_5.png)

*`create` in `odoo/orm/fields.py` — Write the value of ``self`` on the given records, which have just*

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

---

# delete · registry.py:296-302

- `delete` in `odoo/orm/registry.py` — Delete the registry linked to a given database.
- `odoo/orm/registry.py` L296–302

![delete · registry.py:296-302](cards/snippet_6.png)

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

# write · models.py:4334-4381

- `write` in `odoo/orm/models.py` — Update all records in ``self`` with the provided values.
- `odoo/orm/models.py` L4334–4381

![write · models.py:4334-4381](cards/orm-write.png)

*`write` in `odoo/orm/models.py` — Update all records in ``self`` with the provided values.*

```python
    def write(self, vals: ValuesType) -> typing.Literal[True]:
        """ Update all records in ``self`` with the provided values.

        :param vals: fields to update and the value to set on them
        :raise AccessError: if user is not allowed to modify the specified records/fields
        :raise ValidationError: if invalid values are specified for selection fields
        :raise UserError: if a loop would be created in a hierarchy of objects a result of the operation (such as setting an object as its own parent)

        * For numeric fields (:class:`~odoo.fields.Integer`,
          :class:`~odoo.fields.Float`) the value should be of the
          corresponding type
        * For :class:`~odoo.fields.Boolean`, the value should be a
          :class:`python:bool`
        * For :class:`~odoo.fields.Selection`, the value should match the
          selection values (generally :class:`python:str`, sometimes
          :class:`python:int`)
        * For :class:`~odoo.fields.Many2one`, the value should be the
          database identifier of the record to set
        * The expected value of a :class:`~odoo.fields.One2many` or
          :class:`~odoo.fields.Many2many` relational field is a list of
          :class:`~odoo.fields.Command` that manipulate the relation the
          implement. There are a total of 7 commands:
          :meth:`~odoo.fields.Command.create`,
          :meth:`~odoo.fields.Command.update`,
          :meth:`~odoo.fields.Command.delete`,
          :meth:`~odoo.fields.Command.unlink`,
          :meth:`~odoo.fields.Command.link`,
          :meth:`~odoo.fields.Command.clear`, and
          :meth:`~odoo.fields.Command.set`.
        * For :class:`~odoo.fields.Date` and `~odoo.fields.Datetime`,
          the value should be either a date(time), or a string.

          .. warning::

            If a string is provided for Date(time) fields,
            it must be UTC-only and formatted according to
            :const:`odoo.tools.misc.DEFAULT_SERVER_DATE_FORMAT` and
            :const:`odoo.tools.misc.DEFAULT_SERVER_DATETIME_FORMAT`

        * Other non-relational fields use a string for value
        """
        if not self:
            return True

        self.check_access('write')
        for field_name in vals:
            try:
                self._check_field_access(self._fields[field_name], 'write')
```

---

# Takeaways

- Use cards in docs, social, and talks
- Re-run with a sharper prompt for a different slice
- Enable --hermes for LLM-planned selections
