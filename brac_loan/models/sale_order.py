from odoo import api, fields, models


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    aisp_loan_id = fields.Many2one('aisp.loan', string='Loan No.')
