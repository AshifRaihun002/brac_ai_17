from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class EmployeeIouManagement(models.Model):
    _inherit = 'employee.iou.management'

    payment_method = fields.Selection([('manual', 'Manual'), ('cheque', 'Cheque')], string='Payment Method',
                                      default='manual', tracking=True)
    cheque_type = fields.Selection([('ac_payee', 'A/C payee'), ('cash', 'Cash')], string='Cheque Type', tracking=True,
                                   default='ac_payee')
    cheque_page_id = fields.Many2one("cheque.info.line", string="Cheque Page", readonly=True)
    cheque_number = fields.Char(string="Cheque No", copy=False, tracking=True, readonly=True)
    payment_journal_type = fields.Selection(related='payment_journal_id.type')

    @api.onchange("payment_journal_id", "payment_method", "payment_journal_type")
    def _onchange_journal_id(self):
        if self.payment_method == "manual":
            self.cheque_page_id = False
            self.cheque_number = False
        elif self.payment_method == "cheque":
            self.cheque_page_id = self._get_cheque_page() or False
            self.cheque_number = self.cheque_page_id and self.cheque_page_id.cheque_no

    def _get_cheque_page(self):
        self.ensure_one()

        cheque_page = False

        if (
                self.payment_journal_id
                and self.payment_journal_type == "bank"
                and self.payment_method == "cheque"
        ):
            cheque_page = self.get_cheque(self.payment_journal_id.id)

        return cheque_page

    def get_cheque(self, journal_id: int):
        cheque_info = self.env["cheque.info"].sudo().search(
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

    @api.model_create_multi
    def create(self, vals_list):
        ChequePage = self.env["cheque.info.line"].sudo()

        for vals in vals_list:
            cheque = ChequePage.browse(vals.get("cheque_page_id"))

            if cheque:
                if not cheque.is_available():
                    cheque = self.get_cheque(vals["payment_journal_id"])

                    if not cheque:
                        raise ValidationError(
                            _("No cheque page found for the selected journal!")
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

    def action_create_journal_entry(self):
        res = super().action_create_journal_entry()
        for rec in self:
            if rec.cheque_page_id:
                rec.cheque_page_id.action_use()
                rec.cheque_page_id.write(
                    {
                        "pay_date": rec.disbursed_date if rec.disbursed_date else False,
                        "record_state": "posted",
                        "pay_to": f"{rec.name} - {rec.payment_journal_id.name}",
                    }
                )

        return res
