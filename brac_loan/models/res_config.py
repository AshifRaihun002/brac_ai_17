from odoo import models, fields, api, _


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    loan_product_id = fields.Many2one(
        'product.product',
        string='Loan Product',
        domain=[('detailed_type', '=', 'service')],
        config_parameter='aisp_loan.loan_product_id',
    )

    loan_journal = fields.Many2one('account.journal',
                                  string='Loan Journal',
                                  domain=[('type', '=', 'general')], config_parameter='aisp_loan.loan_journal',
                                  help='journal associated with Insurance Premium configuration.', )