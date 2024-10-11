from odoo import api, fields, models


class InheritBullStation(models.Model):
    _inherit = 'bull.station'

    analytic_account_id = fields.Many2one('account.analytic.account', string='Analytic Account')
