from odoo import api, fields, models, _
from odoo.exceptions import ValidationError
from datetime import timedelta, datetime


class AccountMove(models.Model):
    _inherit = 'account.move'

    loan_id = fields.Many2one('aisp.loan', string='Loan No.')
    loan_amount = fields.Float(string="Installment Amount", related='loan_id.loan_amount')
    installment_qty = fields.Integer(string="Number of Installments")
    installment_start_date = fields.Date(string="Installment Start Date")
    due_day = fields.Integer(string='Due Day', required=True, default=1)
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

    # def button_installment(self):
    #     self.ensure_one()
    #     self.installment_line_ids.unlink()
    #
    #     start_date = self.installment_start_date
    #
    #     if self.installment_qty and self.installment_amount > 0:
    #         installment_amount = self.installment_amount / self.installment_qty
    #         for i in range(self.installment_qty):
    #             sequence = self.name + '/' + 'INS-%03d' % (i + 1)
    #             end_date = start_date + timedelta(days=self.due_day)
    #             self.installment_line_ids.create({
    #                 'name': sequence,
    #                 'from_date': start_date,
    #                 'to_date': end_date,
    #                 'amount': installment_amount,
    #                 'account_move_id': self.id,
    #             })
    #             start_date = end_date + timedelta(days=1)
    #
    # def button_check(self):
    #     for rec in self:
    #         if rec.state == 'draft':
    #             rec.state = 'check'
