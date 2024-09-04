from odoo import api, fields, models


class FeedingLine(models.Model):
    _name = 'feeding.line'
    _description = "Feeding Line"

    animal_id = fields.Many2one('animal.profile', string="Animal ID", help="Animal ID of the Animal")
    product_id = fields.Many2one('product.product', string="Feed", help="Feed of the Animal")
    quantity = fields.Integer(string="Quantity", help="Quantity of the Feed")
    uom_id = fields.Many2one('uom.uom', related="product_id.uom_id", string="UoM", help="UoM of the Feed")
    date = fields.Date(string="Date", help="Date of the Feed")
