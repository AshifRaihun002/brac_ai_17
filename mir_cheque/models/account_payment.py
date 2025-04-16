from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class CheckInhandPayment(models.Model):
    _inherit = "account.payment"
    _description = "Account Payments"

    cheque_reference = fields.Many2one(
        "cheque.receive",
        string="Cheque Reference",
        copy=False,
        tracking=True,
        readonly=True,
    )

    cheque_number = fields.Char(
        string="Cheque No", copy=False, tracking=True, readonly=True
    )
    cheque_type = fields.Selection(
        [("ac_payee", "A/C payee"), ("cash", "Cash")],
        string="Cheque Type",
        copy=False,
        tracking=True,
        readonly=True,
        default="ac_payee",
    )
    cheque_page_id = fields.Many2one(
        "cheque.info.line", string="Cheque Page", readonly=True
    )

    payment_method_code = fields.Char(
        related="payment_method_line_id.code",
    )
    payment_date = fields.Date(string="Payment Date", default=fields.Date.context_today)

    status = fields.Selection(
        [
            ("draft", "Draft"),
            ("confirm", "Confirm"),
            ("approved", "Approved"),
            ("posted", "Posted"),
            ("cancel", "Cancel"),
        ],
        string="Stage",
        default="draft",
        readonly=True,
        compute="_compute_status",
        store=True,
        tracking=True,
    )

    pay_to = fields.Char(string="Pay To")

    _sql_constraints = [
        (
            "unique_cheque_page_id",
            "unique (cheque_page_id, cheque_number)",
            "The cheque page must be unique!",
        ),
        (
            "unique_cheque_reference",
            "unique (cheque_reference, cheque_number)",
            "The cheque reference must be unique!",
        ),
    ]

    def button_approve_payment(self):
        invalid_records = self.filtered(lambda s: s.payment_type == "outbound" or s.payment_type == "inbound")

        if invalid_records:
            raise ValidationError(
                _("Please make sure that all the records are in Confirm state and Payment Type is Vendor Payment")
            )

        for rec in self:
            rec.status = "approved"

    def batch_payment_approve(self):
        invalid_records = self.filtered(lambda s: s.payment_type == "outbound" and s.status != "confirm" or s.payment_type == "inbound")

        if invalid_records:
            raise ValidationError(
                _("Please make sure that all the records are in Confirm state and Payment Type is Vendor Payment")
            )

        for rec in self:
            rec.button_approve_payment()

    @api.depends("move_id.state")
    def _compute_status(self):
        for rec in self:
            rec.status = rec.move_id.state

    @api.onchange("journal_id", "payment_method_line_id", "payment_type")
    def _onchange_journal_id(self):
        if self.payment_method_code != "check_printing":
            self.cheque_page_id = False
            self.cheque_number = False
            self.cheque_reference = False
        elif self.payment_type == "inbound":
            self.cheque_page_id = False
        elif self.payment_type == "outbound":
            self.cheque_reference = False
            self.cheque_page_id = self._get_cheque_page() or False
            self.cheque_number = self.cheque_page_id and self.cheque_page_id.cheque_no

    def _get_cheque_page(self):
        self.ensure_one()

        cheque_page = False

        if (
                self.journal_id
                and self.journal_id.type == "bank"
                and self.payment_method_code == "check_printing"
                and self.payment_type == "outbound"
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

    def fill_stars(self, amount_in_word):
        return f"**{amount_in_word}**"

    def plain_date(self):
        if self.payment_date:
            return self.payment_date.strftime("%d%m%Y")

    def custom_cheque_print(self):
        report_action = self.env.ref("mir_cheque.action_report_cheque_print")
        self.message_post(body=_(f"This Cheque is Printed by {self.env.user.name}"))

        return report_action.report_action(self)

    def button_confirm(self):
        invalid_records = self.filtered(lambda s: s.status != "draft")

        if invalid_records:
            raise ValidationError(
                _("Please make sure that all the records are in Draft state")
            )

        for rec in self:
            rec.status = "confirm"

    def action_post(self):
        for rec in self:
            if rec.cheque_page_id:
                rec.cheque_page_id.action_use()
                rec.cheque_page_id.write(
                    {
                        "payment_id": rec.id,
                        "pay_date": rec.payment_date,
                        "record_state": "posted",
                        "partner_id": rec.partner_id.id,
                    }
                )

        return super().action_post()

    def action_cancel(self):
        for rec in self:
            if rec.cheque_page_id:
                rec.cheque_page_id.write(
                    {
                        'state': 'cancel',
                        'record_state': 'Cancel',
                    }
                )

                rec.sudo().message_post(
                    body=_(
                        "The payment has been cancelled from %s",
                        rec.cheque_page_id._get_html_link(),
                    )
                )

        return super().action_cancel()

    @api.model_create_multi
    def create(self, vals_list):
        ChequePage = self.env["cheque.info.line"].sudo()

        for vals in vals_list:
            cheque = ChequePage.browse(vals.get("cheque_page_id"))

            if cheque:
                if not cheque.is_available():
                    cheque = self.get_cheque(vals["journal_id"])

                    if not cheque:
                        raise ValidationError(
                            _("No cheque page found for selected journal!!")
                        )
                    vals["cheque_number"] = cheque.cheque_no
                    vals["cheque_page_id"] = cheque.id

                cheque.write(
                    {
                        "state": "reserved",
                        "partner_id": vals.get("partner_id"),
                        "record_state": vals.get("state"),
                    }
                )

        return super().create(vals_list)

    def action_draft(self):
        res = super().action_draft()
        for rec in self:
            if rec.cheque_page_id:
                rec.cheque_page_id.state = 'draft'

        return res


class AccountPaymentRegister(models.TransientModel):
    _inherit = "account.payment.register"

    cheque_number = fields.Char(string="Cheque No", copy=False, readonly=True)
    cheque_type = fields.Selection(
        [("ac_payee", "A/C payee"), ("cash", "Cash")],
        string="Cheque Type",
        copy=False,
        default="ac_payee",
    )
    cheque_page_id = fields.Many2one(
        "cheque.info.line", string="Cheque Page", readonly=True
    )

    payment_method_code = fields.Char(
        related="payment_method_line_id.code",
    )

    @api.onchange("journal_id", "payment_method_line_id", "payment_type")
    def _onchange_journal_id(self):
        if self.payment_method_code != "check_printing":
            self.cheque_page_id = False
            self.cheque_number = False
        elif self.payment_type == "outbound":
            self.cheque_page_id = self._get_cheque_page() or False
            self.cheque_number = self.cheque_page_id and self.cheque_page_id.cheque_no

    def _get_cheque_page(self):
        self.ensure_one()

        cheque_page = False

        if (
                self.journal_id
                and self.journal_id.type == "bank"
                and self.payment_method_code == "check_printing"
                and self.payment_type == "outbound"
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

    def _create_payment_vals_from_wizard(self, batch_result):
        payment_vals = super()._create_payment_vals_from_wizard(batch_result)
        payment_vals.update(
            {
                "cheque_type": self.cheque_type,
                "cheque_number": self.cheque_number,
                "cheque_page_id": self.cheque_page_id.id,
                "payment_date": self.payment_date,
            }
        )

        return payment_vals

    def _create_payment_vals_from_batch(self, batch_result):
        payment_vals = super()._create_payment_vals_from_batch(batch_result)
        payment_vals.update(
            {
                "cheque_type": self.cheque_type,
                "cheque_number": self.cheque_number,
                "cheque_page_id": self.cheque_page_id.id,
                "payment_date": self.payment_date,
            }
        )

        return payment_vals
