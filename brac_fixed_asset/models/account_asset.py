from odoo import api, fields, models, _
from odoo.exceptions import UserError


class AccountAsset(models.Model):
    _inherit = 'account.asset'
    _rec_names_search = ['internal_sequence', 'name']

    internal_sequence = fields.Char(string='Internal Sequence', readonly=False, copy=False)
    asset_user_id = fields.Many2one('hr.employee', string='Responsible User')
    asset_location_id = fields.Many2one('stock.warehouse', string='Asset Location')
    department_id = fields.Many2one('hr.department', string='Department')
    short_code = fields.Char(string='Code', help='Short code of the Asset Model')
    salvage_value = fields.Monetary(string='Not Depreciable Value', default=1.0,
                                    help="It is the amount you plan to have that you cannot depreciate.")


    def validate(self):
        # Call the original validate method using super to keep existing functionality
        res = super(AccountAsset, self).validate()

        # Generate the internal sequence for each asset if it's not already set
        for asset in self:
            # if not asset.asset_user_id or not asset.asset_location_id:
            #     raise UserError(_('Please Select Asset Location and Asset User!'))
            if not asset.internal_sequence:
                # Retrieve the short code from the model if available
                # if not asset.model_id:
                #     raise UserError(_('Please select a Model!'))

                short_code = asset.model_id.short_code or ''

                # Generate the sequence using the configured sequence for 'account.asset.sequence'
                sequence = self.env['ir.sequence'].next_by_code('account.asset.sequence') or _('New')

                # Concatenate short code with sequence number if short code is present
                asset.internal_sequence = f"{short_code}-{sequence}" if short_code else sequence

        return res

