from odoo import models, fields, api, _


class AssetModifyWizard(models.TransientModel):
    _inherit = 'asset.modify'

    gross_increase_value = fields.Monetary(string='Gross Increase Value')

    @api.onchange('gross_increase_value')
    def _onchange_gross_increase_value(self):
        for rec in self:
            if rec.gross_increase_value:
                value_residual = rec.value_residual + rec.gross_increase_value
                rec.value_residual = value_residual

