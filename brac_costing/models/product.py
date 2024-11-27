from odoo import models, fields, api, _


class ProductTemplate(models.Model):
    _inherit = 'product.template'

    overhead_suspense_account_id = fields.Many2one('account.account', string='Overhead Suspense Account')