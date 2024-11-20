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


class AccountMoveLine(models.Model):
    _inherit = 'account.move.line'

    def action_register_payment(self):
        ''' Open the account.payment.register wizard to pay the selected journal items.
        :return: An action opening the account.payment.register wizard.
        '''

        result = super().action_register_payment()

        loan_install_id = self.env.context.get('loan_installment_id', False)

        result['context']['default_is_loan'] = loan_install_id != False
        result['context']['default_loan_installment_id'] = loan_install_id

        return result
