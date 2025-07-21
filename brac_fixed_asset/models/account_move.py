from odoo import api, fields, models, _
from odoo.exceptions import UserError


class InheritAccountMove(models.Model):
    _inherit = 'account.move'

    def _auto_create_asset(self):
        assets = super(InheritAccountMove, self)._auto_create_asset()
        # Loop through each move to map and update the custom fields from account.move.line to the created assets
        for asset in assets:
            for line in asset.original_move_line_ids:
                if not line.asset_user_id or not line.asset_location_id:
                    raise UserError(_('Please Select Asset Location and Asset User!'))
                else:
                    asset.write({
                        'asset_user_id': line.asset_user_id.id,
                        'asset_location_id': line.asset_location_id.id,
                        'department_id': line.department_id.id,
                        'product_id': line.product_id.id,
                        'quantity': 1 if line.account_id.multiple_assets_per_line else line.quantity
                    })

        return assets

    def _post(self, soft=True):
        posted = super()._post(soft)

        posted.sudo()._assign_wip()

        return posted

    def _assign_wip(self):
        for move in self:
            if not move.is_invoice():
                continue
            for move_line in move.line_ids:
                if (move_line.account_id and move_line.asset_wip_id
                    and move_line.account_id == move_line.asset_wip_id.wip_account_id
                    and not (move_line.currency_id or move.currency_id).is_zero(move_line.price_total)
                    and not move_line.asset_ids
                    and not move_line.tax_line_id
                    and move_line.price_total > 0
                    and not (move.move_type in (
                'out_invoice', 'out_refund') and move_line.account_id.internal_group == 'asset')
                ):
                    move_line.asset_wip_id.move_line_ids = [(4, move_line.id)]

    def action_register_payment(self):
        res = super(InheritAccountMove, self).action_register_payment()

        for move in self:
            # Check if there are associated assets in vendor bill
            if move.asset_ids and move.move_type == 'in_invoice':
                # Verify that all assets are in the 'running' state
                non_open_assets = move.asset_ids.filtered(lambda asset: asset.state != 'open')
                if non_open_assets:
                    raise UserError(_(
                        "You cannot register a payment for this move because the following assets are not in the 'Running' stage:\n%s"
                    ) % ", ".join(non_open_assets.mapped('name')))

        return res




class InheritAccountMoveLine(models.Model):
    _inherit = 'account.move.line'

    asset_wip_id = fields.Many2one('asset.wip', string='Asset WIP', domain="[('wip_account_id', '=', account_id)]")

    asset_user_id = fields.Many2one('hr.employee', string='Responsible User')
    asset_location_id = fields.Many2one('stock.warehouse', string='Asset Location')
    department_id = fields.Many2one('hr.department', string='Department')
