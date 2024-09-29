from odoo import api, fields, models


class StockPicking(models.Model):
    _inherit = 'stock.picking'

    transfer_id = fields.Many2one('transfer.distribution', string="Transfer")
    sales_requisition_id = fields.Many2one('sales.requisition', string="Requisition")
    bull_station_id = fields.Many2one('bull.station', string='Bull Station')
