from odoo import api, fields, models, _
from odoo.exceptions import UserError


class StockPicking(models.Model):
    _inherit = "stock.picking"

    # @api.onchange('location_id', 'location_dest_id')
    # def _onchange_locations(self):
    #     res = super()._onchange_locations()
    #
    #     (self.move_line_ids | self.move_line_ids_without_package).update({
    #         "location_id": self.location_id,
    #         "location_dest_id": self.location_dest_id
    #     })
    #
    #     return res

    # def button_validate(self):
    #     for rec in self:
    #         if rec.picking_type_id.code in ['internal', 'outgoing'] and rec.location_id.usage == 'internal':
    #             for line in rec.move_line_ids:
    #                 lot = line.lot_id
    #                 if not lot:
    #                     available_qty = line.product_id.with_context(location=rec.location_id.id).qty_available
    #                     # actual_available_qty = available_qty + line.quantity
    #                 else:
    #                     available_qty = line.product_id.with_context(location=rec.location_id.id,
    #                                                                  lot_id=line.lot_id.id).qty_available
    #                     # actual_available_qty = available_qty + line.quantity
    #
    #                 if available_qty < line.quantity:
    #                     raise UserError(_(
    #                         "The product '%s' is not available in the required quantity at the location '%s'.\n") % (
    #                                     line.product_id.display_name, rec.location_id.display_name))
    #
    #     res = super(StockPicking, self).button_validate()
    #
    #     return res

    def write(self, vals):
        res = super(StockPicking, self).write(vals)
        if 'move_ids_without_package' in vals:
            for rec in self:
                # Get the changes made to move_ids_without_package
                updated_moves = vals.get('move_ids_without_package', [])
                for move in updated_moves:
                    if len(move) > 2 and isinstance(move[2], dict):
                        changes = move[2]  # Dictionary of changed fields and values
                        # Loop through all changed fields and log them
                        for field, value in changes.items():
                            user_name = self.env.user.name
                            rec.message_post(body=_("Field '%s' changed to '%s' by %s") % (field, value, user_name))

        return res

