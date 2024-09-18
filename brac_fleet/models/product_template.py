from odoo import api, fields, models


class ProductTemplate(models.Model):
    _inherit = 'product.template'

    is_driver_cost = fields.Boolean(string="Is Driver's Cost?", default=False, tracking=True,
                                    help="Is this product an driver's cost?")
