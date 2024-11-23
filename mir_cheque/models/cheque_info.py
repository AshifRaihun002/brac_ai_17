from datetime import datetime

from odoo import _, api, fields, models
from odoo.exceptions import UserError


class ChequeInfo(models.Model):
    _name = "cheque.info"
    _description = "Cheque Info"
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
    bank_name = fields.Many2one(
        "account.journal",
        string="Bank Name",
        tracking=True,
        required=True,
        readonly=True,
        copy=True,
        domain=[("type", "=", "bank")],
    )
    total_page = fields.Integer(
        string="Total Page",
        copy=True,
        required=True,
        readonly=True,
    )
    serial_no = fields.Integer(
        string="Cheque Serial No",
        copy=False,
        required=True,
        readonly=True,
        default=0,
    )
    posting_date = fields.Datetime(default=datetime.now(), readonly=True)
    state = fields.Selection(
        [
            ("draft", "Draft"),
            ("activated", "Activated"),
            ("deactivated", "Deactivated"),
            ("done", "Done"),
        ],
        string="State",
        index=True,
        tracking=True,
        copy=False,
        readonly=True,
        default="draft",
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

    line_ids = fields.One2many(
        "cheque.info.line",
        "cheque_id",
        tracking=True,
        copy=False
    )
    # used_cheque_count = fields.Integer(
    #     string="Used Cheque Count", compute="_compute_cheque_count", store=True
    # )
    ready_cheque_count = fields.Integer(
        string="Ready Cheque Count", compute="_compute_cheque_count", store=True
    )

    internal_notes = fields.Html("Internal Notes")

    _sql_constraints = [
        ("name", "unique (name)", "The name of the cheque must be unique!"),
    ]

    @api.constrains("bank_name", "state")
    def _check_bank_wise_unique_cheque(self):
        bank_per_active_cheque = self.sudo().search(
            [("bank_name", "=", self.bank_name.id), ("state", "=", "activated")]
        )

        if len(bank_per_active_cheque) > 1:
            active_cheque = bank_per_active_cheque - self
            raise UserError(
                _(
                    f"Only one cheque can be activated per bank! \n Current Active Cheque: {active_cheque.name}"
                )
            )

    @api.depends("line_ids.state")
    def _compute_cheque_count(self):
        for cheque in self:
            if cheque.line_ids:
                ready_cheque_count = len(
                    cheque.line_ids.filtered(lambda line: line.state == "draft")
                )

                serial_no = (
                    cheque.line_ids.filtered(lambda line: line.state == "draft")
                    .sorted(key=lambda s: s.cheque_no)[0]
                    .cheque_no

                    if ready_cheque_count
                    else 0
                )
                state = cheque.state if ready_cheque_count else "done"

                cheque.write(
                    {
                        "ready_cheque_count": ready_cheque_count,
                        "serial_no": serial_no,
                        "state": state,
                    }
                )

    def action_active(self):
        if self.filtered(lambda cheque: cheque.state not in ("draft", "deactivated")):
            raise UserError(
                _(
                    "You can not activate a cheque which is not in draft/deactivate state!"
                )
            )

        for cheque in self:
            if not cheque.line_ids and cheque.total_page and cheque.serial_no:
                lines = [
                    (0, 0, {"cheque_no": cheque_number})

                    for cheque_number in range(
                        cheque.serial_no, cheque.serial_no + cheque.total_page
                    )
                ]
                cheque.line_ids = lines

            if cheque.line_ids:
                cheque.write({"state": "activated"})

    def action_deactive(self):
        if self.filtered(lambda cheque: cheque.state != "activated"):
            raise UserError(
                _("You can not deactivate a cheque which is not in activated state!")
            )

        return self.write({"state": "deactivated"})

    def action_cancel_cheque_pages(self):
        self.ensure_one()

        pages = self.line_ids.filtered(lambda page: page.line_selection)

        if not pages:
            raise UserError(_("No pages to cancel! Please select some pages!"))
        pages.action_cancel()

    def unlink(self):
        if self.filtered(lambda cheque: cheque.state != "draft"):
            raise UserError(
                _("You can not delete a cheque which is not in draft state!")
            )

        return super().unlink()

    @api.returns("self", lambda value: value.id)
    def copy(self, default=None):
        default = dict(default or {})
        copied_cheque = super().copy(default)
        copied_cheque._message_log(
            body=_("This entry has been duplicated from %s", self._get_html_link())
        )

        return copied_cheque

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            vals["name"] = self.env["ir.sequence"].next_by_code(
                "cheque_info_name"
            ) or _("New")

        return super().create(vals_list)


class ChequeInfoLine(models.Model):
    _name = "cheque.info.line"
    _description = "Cheque Info Line"
    _rec_name = "cheque_no"

    cheque_no = fields.Integer(string="Cheque No", readonly=True, copy=False)
    cheque_id = fields.Many2one("cheque.info", string="Cheque Info", readonly=True)

    pay_date = fields.Date(string="Date", readonly=True)
    payment_id = fields.Many2one("account.payment", string="Payment No", readonly=True)
    partner_id = fields.Many2one("res.partner", string="Vendor", readonly=True)

    requisition_id = fields.Many2one(
        "requisition.master",
        string="Expense No",
        readonly=True,
        store=True,
        domain=[("requisition_type", "=", "money"), ("journal_id.type", "=", "bank")],
    )
    pay_to = fields.Char(string="Expense Pay To", readonly=True)

    line_selection = fields.Boolean(
        string="*",
        default=False
    )

    record_state = fields.Char(string="Record State", readonly=True)
    state = fields.Selection(
        [
            ("draft", "Ready"),
            ("reserved", "Reserved"),
            ("use", "Used"),
            ("cancel", "Cancel"),
        ],
        string="Cheque State",
        index=True,
        copy=False,
        readonly=True,
        default="draft",
    )

    _sql_constraints = [
        (
            "unique_cheque_no",
            "unique (cheque_no, cheque_id)",
            "The cheque number must be unique!",
        ),
    ]

    @api.constrains("state")
    def _validate_cheque_state(self):
        for rec in self:
            if rec.state in ("reserved", "use") and rec.cheque_id.state not in ("activated", "done"):
                raise UserError(_("Cheque is not activated!"))

            if rec.state == "cancel" and rec.cheque_id.state == "done":
                raise UserError(_("You can't cancel a cheque which is done!"))

    def action_reserve(self):
        for cheque in self:
            cheque.write({"state": "reserved"})

    def action_use(self):
        if self.filtered(lambda line: line.state not in ("reserved", "draft")):
            raise UserError(
                _("You can not use a cheque which is not in reserved/draft state!")
            )

        for cheque in self:
            cheque.write({"state": "use"})

    def action_cancel(self):
        for cheque in self:
            cheque.write({"state": "cancel", "record_state": "Cancel", "line_selection": False})

            cancel_payment = self.payment_id
            if cancel_payment:
                cancel_payment.action_draft()
                cancel_payment.action_cancel()
                cancel_payment.status = 'cancel'
                cancel_payment.state = 'cancel'
                cancel_payment.sudo().message_post(
                    body=_(
                        "The payment has been cancelled from %s",
                        cheque._get_html_link(),
                    )
                )
                cheque.cheque_id.sudo().message_post(
                    body=_(
                        "The payment %s has been cancelled from %s",
                        cancel_payment._get_html_link(),
                        cheque._get_html_link()
                    )
                )

    def is_available(self):
        self.ensure_one()

        return self.state == "draft" and self.cheque_id.state == "activated"

    def name_get(self):
        """Get default name"""
        res = [(rec.id, f"{rec.cheque_id.name} #{rec.cheque_no}") for rec in self]

        return res
