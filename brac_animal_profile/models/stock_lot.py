from odoo import api, fields, models, _


class InheritStockLot(models.Model):
    _inherit = 'stock.lot'

    animal_id = fields.Many2one('animal.profile')
