from odoo import models, fields, api, _


class AccountPaymentRegister(models.TransientModel):
    _inherit = 'account.payment.register'

    is_loan = fields.Boolean(string='Loan Payment')
    loan_installment_id = fields.Many2one('aisp.installment')
    installment_line_ids = fields.Binary(string='Installment Lines', compute='_compute_loan_installment_lines')

    @api.depends('is_loan')
    def _compute_loan_installment_lines(self):
        for rec in self:
            rec.installment_line_ids = rec.line_ids.move_id.installment_line_ids.ids

    @api.onchange('is_loan', 'loan_installment_id')
    def _onchange_installment_lines(self):
        for rec in self:
            if rec.is_loan and rec.loan_installment_id:
                rec.amount = rec.loan_installment_id.amount

    @api.depends('can_edit_wizard', 'source_amount', 'source_amount_currency', 'source_currency_id', 'company_id',
                 'currency_id', 'payment_date')
    def _compute_amount(self):
        super()._compute_amount()
        self._onchange_installment_lines()

    def _create_payments(self):
        payments = super()._create_payments()
        if self.is_loan and self.loan_installment_id:
            self.loan_installment_id.write({'status': 'paid',
                                            'payment_date': self.payment_date,
                                            'payment_ids': [[6, 0, payments.ids]]})


        return payments
