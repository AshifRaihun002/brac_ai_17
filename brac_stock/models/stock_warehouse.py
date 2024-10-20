from odoo import api, fields, models


class StockWarehouse(models.Model):
    _inherit = 'stock.warehouse'

    responsible_user_ids = fields.Many2many('res.users', string="Responsible Users")
