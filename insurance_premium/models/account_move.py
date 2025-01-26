from odoo import models, fields, api, _
from datetime import timedelta

from odoo.exceptions import ValidationError


class InheritAccountMoveLine(models.Model):
    _inherit = 'account.move.line'

    is_insurance_line = fields.Boolean(string='Is a insurance Line', default=False)


class InheritAccountMove(models.Model):
    _inherit = 'account.move'
    insurance_move_id = fields.Many2one('account.move', string='Insurance Journal Entry')

    def _check_has_insurance_line(self):
        for record in self:
            for line in record.line_ids:
                if line.is_insurance_line:
                    insurance_journal = self.env['ir.config_parameter'].sudo().get_param('insurance_premium.insurance_journal')
                    expense_account = self.env['ir.config_parameter'].sudo().get_param(
                        'insurance_premium.insurance_expense_account')
                    payable_account = self.env['ir.config_parameter'].sudo().get_param(
                        'insurance_premium.insurance_payable_account')
                    if not (insurance_journal and expense_account and payable_account):
                        raise ValidationError(
                            "Please set the insurance Journal and Expense Account in the insurance Configuration.")
                    # Journal Entry for Customer's Account
                    if len(line.sale_line_ids) == 1:

                        move = self.env['account.move'].sudo().create({
                            # 'name': 'Insurance-'+line.move_name,
                            'move_type': 'entry',
                            'ref': 'Insurance-' + line.move_name,
                            'date': line.sale_line_ids[0].order_id.date_order,
                            'journal_id': int(insurance_journal),
                            'line_ids': [(0, 0, {
                                'name': 'Insurance-' + line.move_name + '-' + line.move_id.partner_id.display_name,
                                'partner_id': line.partner_id.id,
                                'account_id': int(payable_account),
                                'credit': line.sale_line_ids.order_id.brac_insurance_amount,
                                'debit': 0,
                            }), (0, 0, {
                                'name': 'Insurance-' + line.move_name + '-' + line.move_id.partner_id.display_name,
                                'account_id': int(expense_account),
                                'debit': line.sale_line_ids.order_id.brac_insurance_amount,
                                'credit': 0,
                            }), (0, 0, {
                                 'name': 'Insurance-' + line.move_name + '-' + line.move_id.partner_id.display_name,
                                 'account_id': line.account_id.id,
                                 'debit': line.price_subtotal,
                                 'credit': 0,
                             }), (0, 0, {
                                 'name': 'Insurance-' + line.move_name + '-' + line.move_id.partner_id.display_name,
                                 'partner_id': line.partner_id.id,
                                'account_id': int(payable_account),
                                 'debit': 0,
                                 'credit': line.price_subtotal,
                             })],
                        })
                        move.action_post()
                        record.insurance_move_id = move.id


    def action_post(self):
        res = super().action_post()
        self._check_has_insurance_line()
        return res

    def action_view_insurance_journals(self):
        return {
            'name': 'Insurance Journal Entries',
            'type': 'ir.actions.act_window',
            'res_model': 'account.move',
            'view_mode': 'tree,form',
            'domain': [('id', 'in', self.insurance_move_id.ids)],
            'context': {'default_type': 'entry', 'create': False},
        }
