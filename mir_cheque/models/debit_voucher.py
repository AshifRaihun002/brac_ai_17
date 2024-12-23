from odoo import models, fields, api, _
from odoo.exceptions import UserError


class DebitVoucher(models.Model):
    _inherit = 'voucher.entry'

    payment_method = fields.Selection([('manual', 'Manual'), ('cheque', 'Cheque')], string='Payment Method',
                                      default='manual', tracking=True)
    cheque_type = fields.Selection([('ac_payee', 'A/C payee'), ('cash', 'Cash')], string='Cheque Type', tracking=True,
                                   default='ac_payee')
    cheque_page_id = fields.Many2one("cheque.info.line", string="Cheque Page", readonly=True)
    cheque_number = fields.Char(string="Cheque No", copy=False, tracking=True, readonly=True)
    from_journal_type = fields.Selection(related='from_journal_id.type')
    debit_journal_type = fields.Selection(related='deb_payment_journal_id.type')

    @api.onchange("deb_payment_journal_id", "payment_method", "to_journal_id", "from_journal_id")
    def _onchange_journal_id(self):
        if self.payment_method == "manual":
            self.cheque_page_id = False
            self.cheque_number = False
        elif self.payment_method == "cheque":
            cheque_page = (
                    self._get_cheque_page('deb_payment_journal_id') or
                    self._get_cheque_page('from_journal_id')
            )
            self.cheque_page_id = cheque_page or False
            self.cheque_number = cheque_page and cheque_page.cheque_no

    @api.onchange('from_journal_type', 'debit_journal_type')
    def _onchange_journal_type(self):
        if self.from_journal_type != 'bank' or self.debit_journal_type != 'bank':
            self.payment_method = "manual"

    def _get_cheque_page(self, journal_field):
        """
        Retrieves the first available cheque page for the given journal field.

        :param journal_field: The journal field name (e.g., 'deb_payment_journal_id', 'to_journal_id').
        :return: A cheque page record or None.
        """
        self.ensure_one()
        journal = self[journal_field]
        cheque_page = False

        if journal and journal.type == "bank" and self.payment_method == "cheque":
            cheque_page = self.get_cheque(journal.id)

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
            raise UserError(
                _("No activated cheque is associated with the selected journal!")
            )

        cheque = cheque_info.line_ids.filtered(
            lambda s: s.cheque_no == cheque_info.serial_no and s.state == "draft"
        )

        return cheque

    def action_create_journal_entry(self):
        res = super().action_create_journal_entry()
        for rec in self:
            if rec.cheque_page_id:
                rec.cheque_page_id.action_use()
                rec.cheque_page_id.write(
                    {
                        "pay_date": rec.date,
                        "record_state": "posted",
                        "pay_to": f"{rec.name} - {rec.deb_payment_journal_id.name or rec.to_journal_id.name}",
                    }
                )
        return res

    @api.model_create_multi
    def create(self, vals_list):
        ChequePage = self.env["cheque.info.line"].sudo()

        for vals in vals_list:
            cheque = ChequePage.browse(vals.get("cheque_page_id"))

            if cheque:
                if not cheque.is_available():
                    cheque = self.get_cheque(vals["journal_id"])

                    if not cheque:
                        raise UserError(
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
