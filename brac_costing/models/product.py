from odoo import models, fields, api, _


class ProductTemplate(models.Model):
    _inherit = 'product.template'

    overhead_suspense_account_id = fields.Many2one('account.account', string='Overhead Suspense Account')
    is_buck_semen = fields.Boolean(string="Is Buck Semen?", default=False)
    is_jamunapari_semen = fields.Boolean(string="Is Jamunapari Semen?", default=False)
    cost_type_id = fields.Many2one('cost.type', string='Cost Type')