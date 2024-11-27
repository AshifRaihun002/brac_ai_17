from odoo import api, fields, models, _
from odoo.exceptions import ValidationError
from datetime import timedelta, datetime


class AccountMove(models.Model):
    _inherit = 'account.move'

    loan_id = fields.Many2one('aisp.loan', string='Loan No.', domain="""[('aisp_id', '=', partner_id)]""")
    loan_amount = fields.Float(string="Installment Amount", related='loan_id.loan_amount')
    installment_qty = fields.Integer(string="Number of Installments", related='loan_id.installment_qty')
    installment_start_date = fields.Date(string="Installment Start Date", related='loan_id.date')
    due_day = fields.Integer(string='Due Day', required=True, default=1, related='loan_id.due_day')
    installment_line_ids = fields.One2many("aisp.installment", compute='_compute_installment_line_ids', string="Installment Lines")
    state = fields.Selection(selection_add=[('check', 'Checked'), ('posted',)], ondelete={'check': 'set default'})
    loan_move_id = fields.Many2one('account.move', string='Loan Journal Entry')

    @api.constrains('installment_amount')
    def _check_installment_amount(self):
        for rec in self:
            if rec.installment_amount > rec.amount_total or rec.installment_amount < 0.00:
                raise ValidationError(
                    _("Installment amount should not be greater than the total invoice amount or less than 0.00!"))

    @api.depends('loan_id')
    def _compute_installment_line_ids(self):
        for rec in self:
            rec.installment_line_ids = rec.loan_id.installment_line_ids

    def _check_has_loan_line(self):
        for record in self:
            for line in record.line_ids:
                if line.is_loan_line:
                    loan_journal = self.env['ir.config_parameter'].sudo().get_param('aisp_loan.loan_journal')
                    receivable_account = line.move_id.partner_id.property_account_receivable_id
                    if not (loan_journal and receivable_account):
                        raise ValidationError(
                            "Please set the Loan Journal  in the Loan Configuration.")
                    # Journal Entry for Customer's Account
                    if len(line.sale_line_ids) == 1:

                        move = self.env['account.move'].sudo().create({
                            'move_type': 'entry',
                            'ref': 'Loan Adjustment-' + line.loan_installment_id.name,
                            'journal_id': int(loan_journal),
                            'line_ids': [(0, 0, {
                                'name': 'Loan Adjustment-' + line.loan_installment_id.name,
                                'partner_id': line.partner_id.id,
                                'account_id': receivable_account.id,
                                'credit': line.price_subtotal,
                                'debit': 0,
                            }), (0, 0, {
                                'name': 'Loan Adjustment-' + line.loan_installment_id.name,
                                'account_id': line.account_id.id,
                                'debit': line.price_subtotal,
                                'credit': 0,
                            })],
                        })
                        move.action_post()
                        record.loan_move_id = move.id
                        line.loan_installment_id.adjustment_move_id = move.id


    def action_post(self):
        res = super().action_post()
        self._check_has_loan_line()
        return res


class AccountMoveLine(models.Model):
    _inherit = 'account.move.line'

    is_loan_line = fields.Boolean(string='Is Loan Line', default=False, readonly=True)
    loan_installment_id = fields.Many2one('aisp.installment', string='Installment')

    def action_register_payment(self):
        ''' Open the account.payment.register wizard to pay the selected journal items.
        :return: An action opening the account.payment.register wizard.
        '''

        result = super().action_register_payment()

        loan_install_id = self.env.context.get('loan_installment_id', False)

        result['context']['default_is_loan'] = loan_install_id != False
        result['context']['default_loan_installment_id'] = loan_install_id

        return result
