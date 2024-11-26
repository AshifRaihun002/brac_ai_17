from odoo import models, fields, api, _
from odoo.exceptions import ValidationError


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
        move_ids = self.line_ids.mapped('move_id')
        if len(move_ids) > 1:
            for line in move_ids.line_ids:
                if line.is_loan_line:
                    raise ValidationError(_('There is a loan adjustment in any of the selected invoice!'))
        for line in move_ids.line_ids:
            if line.is_loan_line:
                if self.amount < line.price_subtotal:
                    raise ValidationError(_('You must at lease make payment of loan amount'))

        payments = super()._create_payments()
        if self.is_loan and self.loan_installment_id:
            self.loan_installment_id.write({'status': 'paid',
                                            'payment_date': self.payment_date,
                                            'payment_ids': [[6, 0, payments.ids]]})

        move_ids = self.line_ids.mapped('move_id')
        if len(move_ids) == 1:
            for line in move_ids.line_ids:
                if line.is_loan_line:

                    reconciled_lines = self.env['account.move.line']
                    adjust_move_line = line.loan_installment_id.aisp_loan_id.invoice_id.line_ids.filtered(lambda line: line.account_id.account_type == 'asset_receivable' and line.account_id == self.partner_id.property_account_receivable_id)
                    loan_move_line = line.loan_installment_id.adjustment_move_id.line_ids.filtered(lambda line: line.account_id.account_type == 'asset_receivable' and line.account_id == self.partner_id.property_account_receivable_id)
                    reconciled_lines += loan_move_line
                    reconciled_lines += adjust_move_line

                    wizard = self.env['account.reconcile.wizard'].with_context(
                        active_model='account.move.line',
                        active_ids=reconciled_lines.ids,
                    ).new({'allow_partials': True})
                    res = wizard.reconcile()

                    line.loan_installment_id.write({'status': 'paid',
                                                    'payment_date': self.payment_date,
                                                    'payment_ids': [[6, 0, payments.ids]]})


        return payments
