from odoo import models, fields, api

class SaleOrder(models.Model):
    _inherit = 'sale.order'

    brac_contribution_jss = fields.Float(string='BRAC Contribution to JSS')
    aisp_contribution_jss = fields.Float(string='AISP Contribution to JSS')
