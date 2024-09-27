from odoo import api, fields, models


class StockMoveLine(models.Model):
    _inherit = 'stock.move.line'

    is_ncp_move = fields.Boolean(string='Is NCP?', default=False, readonly=True)
