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

- ir_http.py:1-28
- report_paperformat.py:1-28
- models.py:1-28
- model_classes.py:1-28
- models_transient.py:1-28
- models.py:1-28

![ir_http.py:136-167](cards/ir-http.png)

*Answers «Explain the Odoo ORM model lifecycle (create/write) and HTTP request entry for a» — focus: odoo, model, http*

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

---

# ir_http.py:1-28

- Answers «Explain the Odoo ORM model lifecycle (create/write) and HTTP request entry for a» — focus: odoo, model, http
- `odoo/addons/base/models/ir_http.py` L1–28

![ir_http.py:136-167](cards/ir-http.png)

*Answers «Explain the Odoo ORM model lifecycle (create/write) and HTTP request entry for a» — focus: odoo, model, http*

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

---

# report_paperformat.py:1-28

- Answers «Explain the Odoo ORM model lifecycle (create/write) and HTTP request entry for a» — focus: odoo, orm, model, http
- `odoo/addons/base/models/report_paperformat.py` L1–28

![report_paperformat.py:163-194](cards/report-paperformat.png)

*Answers «Explain the Odoo ORM model lifecycle (create/write) and HTTP request entry for a» — focus: odoo, orm, model, http*

```python


class ReportPaperformat(models.Model):
    _name = 'report.paperformat'
    _description = "Paper Format Config"

    name = fields.Char('Name', required=True)
    default = fields.Boolean('Default paper format?')
    format = fields.Selection([(ps['key'], ps['description']) for ps in PAPER_SIZES], 'Paper size', default='A4', help="Select Proper Paper size")
    margin_top = fields.Float('Top Margin (mm)', default=40)
    margin_bottom = fields.Float('Bottom Margin (mm)', default=20)
    margin_left = fields.Float('Left Margin (mm)', default=7)
    margin_right = fields.Float('Right Margin (mm)', default=7)
    page_height = fields.Integer('Page height (mm)', default=False)
    page_width = fields.Integer('Page width (mm)', default=False)
    orientation = fields.Selection([
        ('Landscape', 'Landscape'),
        ('Portrait', 'Portrait')
        ], 'Orientation', default='Landscape')
    header_line = fields.Boolean('Display a header line', default=False)
    header_spacing = fields.Integer('Header spacing', default=35)
    disable_shrinking = fields.Boolean('Disable smart shrinking')
    dpi = fields.Integer('Output DPI', required=True, default=90)
    report_ids = fields.One2many('ir.actions.report', 'paperformat_id', 'Associated reports', help="Explicitly associated reports")
    print_page_width = fields.Float('Print page width (mm)', compute='_compute_print_page_size')
    print_page_height = fields.Float('Print page height (mm)', compute='_compute_print_page_size')
    css_margins = fields.Boolean('Use css margins', default=False)

    @api.constrains('format')
    def _check_format_or_page(self):
        if self.filtered(lambda x: x.format != 'custom' and (x.page_width or x.page_height)):
            raise ValidationError(self.env._('You can select either a format or a specific page width/height, but not both.'))
```

---

# models.py:1-28

- Answers «Explain the Odoo ORM model lifecycle (create/write) and HTTP request entry for a» — focus: odoo, orm, model
- `odoo/orm/models.py` L1–28

![models.py:4333-4364](cards/models.png)

*Answers «Explain the Odoo ORM model lifecycle (create/write) and HTTP request entry for a» — focus: odoo, orm, model*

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
```

---

# model_classes.py:1-28

- Answers «Explain the Odoo ORM model lifecycle (create/write) and HTTP request entry for a» — focus: odoo, orm, model
- `odoo/orm/model_classes.py` L1–28

![model_classes.py:140-171](cards/model-classes.png)

*Answers «Explain the Odoo ORM model lifecycle (create/write) and HTTP request entry for a» — focus: odoo, orm, model*

```python


def is_model_definition(cls: type) -> bool:
    """ Return whether ``cls`` is a model definition class. """
    return isinstance(cls, models.MetaModel) and getattr(cls, 'pool', None) is None


def is_model_class(cls: type) -> bool:
    """ Return whether ``cls`` is a model registry class. """
    return getattr(cls, 'pool', None) is not None


def add_to_registry(registry: Registry, model_def: type[BaseModel]) -> type[BaseModel]:
    """ Add a model definition to the given registry, and return its
    corresponding model class.  This function creates or extends a model class
    for the given model definition.
    """
    assert is_model_definition(model_def)

    if hasattr(model_def, '_constraints'):
        _logger.warning("Model attribute '_constraints' is no longer supported, "
                        "please use @api.constrains on methods instead.")
    if hasattr(model_def, '_sql_constraints'):
        _logger.warning("Model attribute '_sql_constraints' is no longer supported, "
                        "please define models.Constraint on the model.")

    # all models except 'base' implicitly inherit from 'base'
    name = model_def._name
    parent_names = list(model_def._inherit)
    if name != 'base':
        parent_names.append('base')
```

---

# models_transient.py:1-28

- Answers «Explain the Odoo ORM model lifecycle (create/write) and HTTP request entry for a» — focus: odoo, orm, model
- `odoo/orm/models_transient.py` L1–28

![models_transient.py:8-39](cards/models-transient.png)

*Answers «Explain the Odoo ORM model lifecycle (create/write) and HTTP request entry for a» — focus: odoo, orm, model*

```python


class TransientModel(Model):
    """ Model super-class for transient records, meant to be temporarily
    persistent, and regularly vacuum-cleaned.

    A TransientModel has a simplified access rights management, all users can
    create new records, and may only access the records they created. The
    superuser has unrestricted access to all TransientModel records.
    """
    _auto: bool = True          # automatically create database backend
    _register: bool = False     # not visible in ORM registry, meant to be python-inherited only
    _abstract = False           # not abstract
    _transient = True           # transient

    # default values for _transient_vacuum()
    _transient_max_count = lazy_classproperty(lambda _: int(config.get('osv_memory_count_limit')))
    "maximum number of transient records, unlimited if ``0``"
    _transient_max_hours = lazy_classproperty(lambda _: float(config.get('transient_age_limit')))
    "maximum idle lifetime (in hours), unlimited if ``0``"

    @api.autovacuum
    def _transient_vacuum(self):
        """Clean the transient records.

        This unlinks old records from the transient model tables whenever the
        :attr:`_transient_max_count` or :attr:`_transient_max_hours` conditions
        (if any) are reached.

        Actual cleaning will happen only once every 5 minutes. This means this
        method can be called frequently (e.g. whenever a new record is created).
```

---

# models.py:1-28

- Answers «Explain the Odoo ORM model lifecycle (create/write) and HTTP request entry for a» — focus: odoo, model, http
- `odoo/addons/test_http/models.py` L1–28

![models.py:8-39](cards/models-2.png)

*Answers «Explain the Odoo ORM model lifecycle (create/write) and HTTP request entry for a» — focus: odoo, model, http*

```python


class Test_HttpStargate(models.Model):
    _name = 'test_http.stargate'
    _description = 'Stargate'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char(required=True, store=True, compute='_compute_name', readonly=False)
    address = fields.Char(required=True)
    sgc_designation = fields.Char(store=True, compute='_compute_sgc_designation')
    galaxy_id = fields.Many2one('test_http.galaxy', required=True)
    has_galaxy_crystal = fields.Boolean(store=True, compute='_compute_has_galaxy_crystal', readonly=False)
    glyph_attach = fields.Image(attachment=True)
    glyph_inline = fields.Image(attachment=False)
    glyph_related = fields.Image('Glyph 128', related='glyph_attach', max_width=128, max_height=128, store=True)
    glyph_compute = fields.Image(compute='_compute_glyph_compute')
    galaxy_picture = fields.Image(related='galaxy_id.picture', attachment=True, store=False)
    availability = fields.Float(default=0.99, aggregator="avg")
    last_use_date = fields.Date()

    _address_length = models.Constraint(
        'CHECK(LENGTH(address) = 6)',
        "Local addresses have 6 glyphs",
    )

    @api.depends('galaxy_id')
    def _compute_has_galaxy_crystal(self):
        milky_way = self.env.ref('test_http.milky_way')
        for gate in self:
            gate.has_galaxy_crystal = gate.galaxy_id == milky_way

    @api.depends('sgc_designation')
```

---

# Takeaways

- Use cards in docs, social, and talks
- Re-run with a sharper prompt for a different slice
- Enable --hermes for LLM-planned selections
