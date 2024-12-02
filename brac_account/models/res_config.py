from odoo import api, fields, models


class ResConfigSettingsLiquidNitrogen(models.TransientModel):
    _inherit = 'res.config.settings'

    analytic_account_id = fields.Many2one('account.analytic.account', string='Default Analytic Account',
                                                  related='company_id.analytic_account_id', readonly=False, check_company=True)


class ResCompany(models.Model):
    _inherit = 'res.company'

    analytic_account_id = fields.Many2one('account.analytic.account', string='Default Analytic Account', check_company=True)