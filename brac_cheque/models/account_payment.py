from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class CheckInhandPayment(models.Model):
    _inherit = "account.payment"
    _description = "Account Payments"

    cheque_type = fields.Selection([("ac_payee", "A/C payee"), ("cash", "Cash")],
        string="Cheque Type", copy=False, tracking=True, default="ac_payee")

    payment_date = fields.Date(string="Payment Date", default=fields.Date.context_today)

    def plain_date(self):
        if self.date:
            return self.payment_date.strftime("%d%m%Y")

    def get_amount_in_words(self):
        self.ensure_one()

        cur = self.env.company.currency_id
        return cur.amount_to_text(self.amount)

    def custom_cheque_print(self):
        report_action = self.env.ref("brac_cheque.action_report_cheque_print")

        return report_action.report_action(self)