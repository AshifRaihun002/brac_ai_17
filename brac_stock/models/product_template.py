from odoo import api, fields, models


class ProductTemplate(models.Model):
    _inherit = 'product.template'

    is_semen_container = fields.Boolean(string='Is Semen Container', default=False)
    is_ln2_product = fields.Boolean(string='Is LN2', default=False)
