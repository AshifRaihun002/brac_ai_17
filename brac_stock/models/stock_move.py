from odoo import models, fields, api, _


class StockMove(models.Model):
    _inherit = 'stock.move'

    product_on_hand_qty = fields.Float(string='On Hand Quantity', compute='_compute_product_on_hand_qty', store=True)

    @api.depends('product_id', 'location_id')
    def _compute_product_on_hand_qty(self):
        for move in self:
            move.product_on_hand_qty = self.env['stock.quant'].sudo()._get_available_quantity(move.product_id,
                                                                                              move.location_id) if move.product_id else 0
