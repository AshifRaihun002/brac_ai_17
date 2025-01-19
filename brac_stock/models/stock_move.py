from odoo import models, fields, api, _
from odoo.exceptions import ValidationError


class StockMove(models.Model):
    _inherit = 'stock.move'

    product_on_hand_qty = fields.Float(string='On Hand Quantity', compute='_compute_product_on_hand_qty', store=True)

    @api.depends('product_id', 'location_id')
    def _compute_product_on_hand_qty(self):
        for move in self:
            move.product_on_hand_qty = self.env['stock.quant'].sudo()._get_available_quantity(move.product_id,
                                                                                              move.location_id) if move.product_id else 0


# class StockMoveLine(models.Model):
#     _inherit = 'stock.move.line'
#
#     @api.constrains('lot_id', 'quantity', 'location_id', 'product_id')
#     def _check_quantity(self):
#         for rec in self:
#             if not rec.state in ('assigned', 'done', 'cancelled'):
#                 if rec.lot_id:
#                     quant = self.env['stock.quant'].sudo().search([('lot_id', '=', rec.lot_id.id),
#                                                             ('product_id', '=', rec.product_id.id),
#                                                             ('location_id', '=', rec.location_id.id),
#                                                             ('location_id.usage', '=', 'internal')])
#                     if quant:
#                         available_qty = sum(quant.mapped('available_quantity'))
#                         if rec.quantity > available_qty:
#                             raise ValidationError(_('Quantity is greater than available quantity for the product {}!'.format(rec.product_id.name)))
#                 else:
#
#                     quant = self.env['stock.quant'].sudo().search([('product_id', '=', rec.product_id.id),
#                                                             ('location_id', '=', rec.location_id.id),
#                                                             ('location_id.usage', '=', 'internal')])
#                     if quant:
#                         available_qty = sum(quant.mapped('available_quantity'))
#                         if rec.quantity > available_qty:
#                             raise ValidationError(_('Quantity is greater than available quantity for the product {}!'.format(rec.product_id.name)))
