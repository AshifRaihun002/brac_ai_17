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
                    })

        return assets


class InheritAccountMoveLine(models.Model):
    _inherit = 'account.move.line'

    asset_user_id = fields.Many2one('hr.employee', string='Responsible User')
    asset_location_id = fields.Many2one('stock.warehouse', string='Asset Location')
    department_id = fields.Many2one('hr.department', string='Department')
