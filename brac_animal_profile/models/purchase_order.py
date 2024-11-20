from odoo import api, fields, models


class PurchaseOrder(models.Model):
    _inherit = 'purchase.order'

    is_animal_purchase = fields.Boolean(string="Is Animal Purchase?", default=False, tracking=True,
                                        help="Is this purchase order for animal purchasing?")


class PurchaseOrderLine(models.Model):
    _inherit = 'purchase.order.line'

    date_of_birth = fields.Date(string="Date of Birth", help="Date of Birth of the Animal")
    specification = fields.Text(string="Specification", help="Specification of the Animal")
    blood_percentage_id = fields.Many2one('blood.percentage', related='product_id.blood_percentage_id',
                                          string="Blood Percentage",
                                          help="Blood Percentage of the Animal")
    breed_id = fields.Many2one('animal.breed', related='product_id.breed_id', string="Breed",
                               help="Breed of the Animal")
