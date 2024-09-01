from odoo import api, fields, models, _
from odoo.exceptions import UserError


class AdjustmentLines(models.Model):
    _name = 'adjustment.line'
    _description = 'Advance Lines'

    name = fields.Char(string='Adjustment No.', readonly=True)
    date = fields.Date(string="Date", required=True, help="Date of the Adjustment")
    amount = fields.Float(string="Amount", help="Amount of the Adjustment")
    status = fields.Selection([('due', 'Due'), ('adjusted', 'Adjustment')])
    adjustment_id = fields.Many2one('advance.third.party', string="Adjustment")

    def auto_adjust_due_lines(self):
        pass
        # due_lines = self.search([('status', '=', 'due'), ('date', '<=', fields.Date.today())])
        #
        # for line in due_lines:
        #     # Ensure related fields are present
        #     if not line.adjustment_id.journal_id or not line.adjustment_id.debit_account_id:
        #         raise UserError(_("Please provide the journal and debit account for the related advance adjustment."))
        #
        #     # Create the account.move for adjustment
        #     move_vals = {
        #         'name': '/',
        #         'state': 'draft',
        #         'ref': f"Adjustment for {line.name}",
        #         'date': fields.Date.today(),
        #         'journal_id': line.adjustment_id.journal_id.id,
        #         'advance_id': line.adjustment_id.id,
        #         'line_ids': [
        #             (0, 0, {
        #                 'account_id': line.adjustment_id.debit_account_id.id,
        #                 'name': f"Adjustment for {line.name}",
        #                 'debit': line.amount,
        #                 'credit': 0.0,
        #             }),
        #             (0, 0, {
        #                 'account_id': line.adjustment_id.journal_id.default_account_id.id,
        #                 'name': f"Adjustment for {line.name}",
        #                 'debit': 0.0,
        #                 'credit': line.amount,
        #             }),
        #         ],
        #     }
        #
        #     move = self.env['account.move'].sudo().create(move_vals)
        #     move.action_post()
        #
        #     # Mark the line as adjusted
        #     line.status = 'adjusted'
        #
        #     # Log a message on the related advance
        #     line.adjustment_id.message_post(body=_(
        #         f"Adjustment done automatically for {line.name} on {fields.Date.today()}."
        #     ))
