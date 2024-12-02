from datetime import timedelta

from odoo import _, api, fields, models
from odoo.exceptions import UserError


class ReceiveCheck(models.Model):
    _name = "cheque.receive"
    _description = "Check Receive"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "id desc"
    _rec_name = "name"

    name = fields.Char(
        string="Reference",
        default=lambda s: _("New"),
        index="trigram",
        copy=False,
        readonly=True,
        required=True,
    )
    date = fields.Date(
        string="Date",
        required=True,
        copy=False,
        readonly=True,
        tracking=True,
        default=fields.Date.context_today,
    )
    partner_id = fields.Many2one(
        "res.partner",
        string="Party Name",
        required=True,
        readonly=True,
        tracking=True,
    )
    cheque_number = fields.Char(
        string="Cheque No",
        required=True,
        copy=False,
        tracking=True,
        readonly=True,
    )
    cheque_date = fields.Date(
        string="Cheque Date"
    )
    bank_id = fields.Many2one(
        "res.bank",
        string="Bank Name",
        required=True,
        tracking=True,
        readonly=True,
    )

    bank_branch = fields.Char(
        string="Branch",
        required=True,
        tracking=True,
        readonly=True,
    )
    amount = fields.Float(
        required=True,
        digits=(16, 3),
        string="Amount",
        tracking=True,
    )
    money_receive_no = fields.Char(
        string="Money Receive No",
        required=True,
        tracking=True,
        readonly=True,
    )
    responsible_name = fields.Char(
        required=True,
        string="Responsible Name",
        tracking=True,
        readonly=True,
    )
    zone = fields.Many2one(
        "account.group",
        string="Zone",
        required=True,
        tracking=True,
    )
    journal_id = fields.Many2one(
        "account.journal",
        string="Deposit Bank",
        domain=[("type", "=", "bank")],
        tracking=True,
        copy=False,
    )
    deposit_date = fields.Date(
        string="Deposit Date",
        tracking=True,
        copy=False,
    )
    state = fields.Selection(
        [
            ("ready", "Ready"),
            ("clearing", "Clearing"),
            ("honoured", "Honoured"),
            ("dishonour", "Dishonour"),
            ("returned", "Returned"),
        ],
        string="State",
        index=True,
        tracking=True,
        copy=False,
        readonly=True,
        default="ready",
    )
    clearing_date = fields.Date(string="Clearing Date", readonly=True, copy=False)
    clearing2_date = fields.Date(string="Clearing-2 Date", readonly=True, copy=False)
    clearing3_date = fields.Date(string="Clearing-3 Date", readonly=True, copy=False)
    honoured_date = fields.Date(string="Honoured Date", readonly=True, copy=False)
    returned_date = fields.Date(string="Returned Date", readonly=True, copy=False)
    dishonour_date = fields.Date(string="Dishonour Date", readonly=True, copy=False)
    dishonour2_date = fields.Date(string="Dishonour-2 Date", readonly=True, copy=False)
    dishonour3_date = fields.Date(string="Dishonour-3 Date", readonly=True, copy=False)
    expiry_date = fields.Date(
        string="Expiry Date",
        copy=False,
    )

    payment_id = fields.Many2one(
        "account.payment",
        string="Payment Reference",
        copy=False,
        readonly=True,
    )
    bounce_count = fields.Integer(
        string="Total Bounced", default=0, readonly=True, copy=False
    )
    clearing_count = fields.Integer(
        string="Total Cleared", default=0, readonly=True, copy=False
    )
    info_name = fields.Char(
        string="Name",
        tracking=True
    )
    info_designation = fields.Char(
        string="Designation",
        tracking=True
    )
    info_phone = fields.Char(
        string="Phone No",
        tracking=True
    )
    note = fields.Text(string="Note", tracking=True)
    cheque_status = fields.Char(
        string="Cheque Status"
    )
    cheque_type = fields.Selection(
        [
            ("regular", "Regular"),
            ("bg", "BG"),
            ("security", "Security"),
        ],
        string="Cheque Type",
        tracking=True,
        copy=False,
        default="regular"
    )
    payment_type = fields.Selection(
        [("ac_payee", "A/C payee"), ("cash", "Cash")],
        string="Payment Type",
        copy=False,
        tracking=True,
        default="ac_payee"
    )
    deposit_branch = fields.Char(
        string="Deposit Branch",
        copy=False,
        tracking=True
    )

    user_id = fields.Many2one(
        "res.users",
        string="Responsible",
        default=lambda self: self.env.user,
        check_company=True,
        readonly=True,
        tracking=True,
        copy=False
    )
    company_id = fields.Many2one(
        "res.company",
        string="Company",
        readonly=True,
        tracking=True,
        required=True,
        index=True,
        default=lambda self: self.env.company
    )

    is_mail_sent = fields.Boolean(string="Is Mail Sent", default=False)

    _sql_constraints = [
        ("name", "unique (name)", "The name must be unique!"),
        (
            "check_bounce_count",
            "CHECK(bounce_count <= 3)",
            "The bounce count must be less than or equal to 3!",
        ),
        (
            "check_clearing_count",
            "CHECK(clearing_count <= 3)",
            "The clearing count must be less than or equal to 3!",
        ),
    ]

    @api.onchange("cheque_date")
    def _onchange_cheque_date(self):
        if self.cheque_date:
            self.expiry_date = self.cheque_date + timedelta(days=180)

    def action_clearing(self):
        self.ensure_one()

        if self.cheque_number in ("0", "00", "000"):
            raise UserError(_(f"Cheque Number can't be {self.cheque_number}!"))

        if not self.deposit_date:
            raise UserError(_("Deposit Date field can't be empty!"))

        if not self.journal_id:
            raise UserError(_("Deposit Bank field can't be empty!"))

        cnt = self.clearing_count

        if cnt > 2:
            raise UserError(_("You can not clear more than 3 times!"))

        self.write(
            {
                "state": "clearing",
                f"clearing{(cnt+1) if cnt else ''}_date": self.deposit_date,
                "clearing_count": cnt + 1,
            }
        )

    def action_bounce(self):
        self.ensure_one()

        cnt = self.bounce_count

        if cnt > 2:
            raise UserError(_("You can not bounce more than 3 times!"))

        self.write(
            {
                "state": "dishonour",
                f"dishonour{(cnt+1) if cnt else ''}_date": fields.Date.today(),
                "bounce_count": cnt + 1,
            }
        )

    def action_reset_to_ready(self):
        if self.filtered(
            lambda cheque: cheque.state != "dishonour" or cheque.bounce_count >= 3
        ):
            raise UserError(
                _(
                    "You can not reset to ready a cheque which is not dishonoured or bounced 3 times!"
                )
            )

        for cheque in self:
            cheque.write({"state": "ready"})

    def action_return(self):
        self.write({"state": "returned", "returned_date": fields.Date.today()})

    def action_honoured(self):
        self.ensure_one()
        payment_method_line_id = self.journal_id._get_available_payment_method_lines(
            "inbound"
        ).filtered(lambda line: line.code == "check_printing")

        if not payment_method_line_id:
            raise UserError(
                _(
                    "Cheque is not available for incoming payments in this journal/bank account!"
                )
            )

        if len(payment_method_line_id) > 1:
            payment_method_line_id = payment_method_line_id[0]

        vals = {
            "cheque_reference": self.id,
            "cheque_number": self.cheque_number,
            "cheque_type": self.payment_type,
            "payment_method_line_id": payment_method_line_id.id,
            "partner_type": "customer",
            "payment_type": "inbound",
            "partner_id": self.partner_id.id,
            "amount": self.amount,
            "journal_id": self.journal_id.id,
            "date": self.deposit_date,
            "payment_date": self.deposit_date,
            "state": "draft",
            "company_id": self.company_id.id,
            "name": self.env["ir.sequence"]
            .with_context(ir_sequence_date=self.date)
            .next_by_code("account.payment.customer.invoice"),
        }

        payment_id = self.env["account.payment"].create(vals)
        payment_id.action_post()

        self.sudo().message_post(
            body=_(
                "The Payment %s has been created.",
                payment_id._get_html_link(),
            )
        )
        payment_id.sudo().message_post(
            body=_(
                "This Payment has been created for cheque %s.",
                self._get_html_link(),
            )
        )

        self.write(
            {
                "state": "honoured",
                "honoured_date": self.deposit_date,
                "payment_id": payment_id.id,
            }
        )

    def unlink(self):
        if self.filtered(lambda cheque: cheque.state == "honoured"):
            raise UserError(_("You can not delete a cheque which is honoured!"))

        return super().unlink()

    @api.returns("self", lambda value: value.id)
    def copy(self, default=None):
        default = dict(default or {})
        default["cheque_number"] = "0"
        copied_cheque = super().copy(default)
        copied_cheque._message_log(
            body=_("This entry has been duplicated from %s", self._get_html_link())
        )

        return copied_cheque

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            vals["name"] = self.env["ir.sequence"].next_by_code(
                "cheque_receive_name"
            ) or _("New")

        return super().create(vals_list)

    def _send_expiration_bank_guarantee_mail(self):
        future_date = fields.Date.today() + timedelta(days=20)
        checks_to_expire = self.sudo().search(
            [("state", "=", "ready"), ("cheque_type", "=", "bg"), ("expiry_date", "=", future_date)])
        for check in checks_to_expire:
            mail_template = check.company_id.cheque_mail_template_id
            mail_template.send_mail(check.id, force_send=True)
            check.write({"is_mail_sent": True})
