from odoo import api, fields, models, _
from odoo.exceptions import UserError


class StockPicking(models.Model):
    _inherit = "stock.picking"

    # def button_validate(self):
    #     res = super(StockPicking, self).button_validate()
    #     for rec in self:
    #         if rec.picking_type_id.code in ['internal', 'outgoing'] and rec.location_id.usage == 'internal':
    #             for line in rec.move_line_ids:
    #                 lot = line.lot_id
    #                 if not lot:
    #                     product_qty_available = self.env['stock.quant'].sudo().search([
    #                         ('product_id', '=', line.product_id.id),
    #                         ('location_id', '=', rec.location_id.id)
    #                     ]).quantity
    #                 else:
    #                     product_qty_available = self.env['stock.quant'].sudo().search([
    #                         ('product_id', '=', line.product_id.id),
    #                         ('location_id', '=', rec.location_id.id),
    #                         ('lot_id', '=', lot.id)
    #                     ]).quantity
    #
    #                 if product_qty_available < line.quantity:
    #                     raise UserError(_(
    #                         "The product '%s' is not available in the required quantity at the location '%s'.\n") % (
    #                                     line.product_id.display_name, rec.location_id.display_name))
    #
    #     return res
