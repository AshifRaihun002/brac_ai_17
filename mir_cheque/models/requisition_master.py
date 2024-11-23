from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class MoneyRequisition(models.Model):
    _inherit = "requisition.master"

    cheque_number = fields.Char(
        string="Cheque No", copy=False, tracking=True, readonly=True
    )
    cheque_type = fields.Selection(
        [("ac_payee", "A/C payee"), ("cash", "Cash")],
        string="Cheque Type",
        copy=False,
        tracking=True,
        default="ac_payee",
        states={"closed": [("readonly", True)], "cancel": [("readonly", True)]},
    )
    cheque_page_id = fields.Many2one(
        "cheque.info.line", string="Cheque Page", readonly=True
    )
    journal_type = fields.Selection(
        related="journal_id.type", store=True, readonly=True, copy=False
    )
    payment_date = fields.Date(string="Payment Date", states={"closed": [("readonly", True)]})

    @api.onchange("journal_id")
    def _onchange_journal_id(self):
        if self.journal_type == "bank" and self.requisition_type == 'money':
            self.cheque_page_id = self._get_cheque_page() or False
            self.cheque_number = self.cheque_page_id and self.cheque_page_id.cheque_no
        else:
            self.cheque_page_id = False
            self.cheque_number = False

    def _get_cheque_page(self):
        self.ensure_one()

        cheque_page = False

        if (
                self.journal_id
                and self.journal_id.type == "bank"
                and self.requisition_type == 'money'
        ):
            cheque_page = self.get_cheque(self.journal_id.id)

        return cheque_page

    def get_cheque(self, journal_id: int):
        cheque_info = self.env["cheque.info"].search(
            [
                ("bank_name", "=", journal_id),
                ("state", "=", "activated"),
            ],
            limit=1,
        )

        if not cheque_info:
            raise ValidationError(
                _("No activated cheque is associated with selected journal!!")
            )

        cheque = cheque_info.line_ids.filtered(
            lambda s: s.cheque_no == cheque_info.serial_no and s.state == "draft"
        )

        return cheque

    def action_post(self):
        res = super().action_post()
        for rec in self:
            cheque = rec.cheque_page_id
            if cheque:
                if not cheque.is_available():
                    cheque = rec.get_cheque(rec.journal_id.id)

                    if not cheque:
                        raise ValidationError(
                            _("No cheque page found for selected journal!!")
                        )
                    rec.cheque_number = cheque.cheque_no
                    rec.cheque_page_id = cheque.id

                cheque.write(
                    {
                        "requisition_id": rec.id,
                        "pay_date": fields.Date.today(),
                        "record_state": "posted",
                        "pay_to": rec.pay_to,
                    }
                )
                cheque.action_use()

        return res

    def custom_cheque_print(self):
        report_action = self.env.ref("mir_cheque.action_money_requisition_cheque")
        self.message_post(body=_(f"Cheque is Printed by {self.env.user.name}"))

        return report_action.report_action(self)

    def get_amount_in_words(self):
        self.ensure_one()

        cur = self.env.company.currency_id
        return cur.amount_to_text(self.requested_amount)

    def plain_date(self):
        if self.payment_date:
            return self.payment_date.strftime("%d%m%Y")
