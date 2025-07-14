from odoo import api, fields, models


class ProductTemplate(models.Model):
    _inherit = 'product.template'

    is_semen_container = fields.Boolean(string='Is Semen Container', default=False)
    is_ln2_container = fields.Boolean(string='Is Ln2 Container', default=False)
    is_ln2_product = fields.Boolean(string='Is LN2', default=False)
    is_straw = fields.Boolean(string='Is Straw', default=False)

    product_code = fields.Char(
        'Product Code', compute='_compute_product_code',
        inverse='_set_product_code', store=True)
    country_of_origin = fields.Many2one('res.country',
        'Country of Origin', compute='_compute_country_of_origin',
        inverse='_set_country_of_origin', store=True)
    product_specification = fields.Char(
        'Product Specification', compute='_compute_product_specification',
        inverse='_set_product_specification', store=True)

    @api.depends('product_variant_ids.product_code')
    def _compute_product_code(self):
        self._compute_template_field_from_variant_field('product_code')

    @api.depends('product_variant_ids.country_of_origin')
    def _compute_country_of_origin(self):
        self._compute_template_field_from_variant_field('country_of_origin')

    @api.depends('product_variant_ids.product_specification')
    def _compute_product_specification(self):
        self._compute_template_field_from_variant_field('product_specification')

    def _set_product_code(self):
        self._set_product_variant_field('product_code')

    def _set_country_of_origin(self):
        self._set_product_variant_field('country_of_origin')

    def _set_product_specification(self):
        self._set_product_variant_field('product_specification')


class ProductProduct(models.Model):
    _inherit = 'product.product'

    product_code = fields.Char(string='Product Code')
    country_of_origin = fields.Many2one('res.country', string='Country of Origin')
    product_specification = fields.Char(string='Product Specification')
