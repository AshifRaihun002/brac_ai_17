from odoo import api, fields, models


class PurchaseOrder(models.Model):
    _inherit = 'purchase.order'

    is_animal_purchase = fields.Boolean(string="Is Animal Purchase?", default=False, tracking=True,
                                        help="Is this purchase order for animal purchasing?")


class PurchaseOrderLine(models.Model):
    _inherit = 'purchase.order.line'

    date_of_birth = fields.Date(string="Date of Birth", help="Date of Birth of the Animal")
