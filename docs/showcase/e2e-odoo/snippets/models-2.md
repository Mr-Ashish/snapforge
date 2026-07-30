# models.py:8-39

Answers «Explain the Odoo ORM model lifecycle (create/write) and HTTP request entry for a» — focus: odoo, model, http

- path: `odoo/addons/test_http/models.py`
- lines: 8–39
- kind: explain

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
