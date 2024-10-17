from odoo import models, fields, api, _
from datetime import timedelta

from odoo.exceptions import ValidationError


class InheritAccountMoveLine(models.Model):
    _inherit = 'account.move.line'

    is_insurance_line = fields.Boolean(string='Is a insurance Line', default=False)


class InheritAccountMove(models.Model):
    _inherit = 'account.move'

    def _check_has_insurance_line(self):
        for record in self:
            for line in record.line_ids:
                if line.is_insurance_line:
                    insurance_journal = self.env['ir.config_parameter'].sudo().get_param('insurance_premium.insurance_journal')
                    expense_account = self.env['ir.config_parameter'].sudo().get_param(
                        'insurance_premium.insurance_expense_account')
                    if not (insurance_journal and expense_account):
                        raise ValidationError(
                            "Please set the insurance Journal and Expense Account in the insurance Configuration.")
                    # Journal Entry for Customer's Account
                    if len(line.sale_line_ids) == 1:
                        self.env['account.move'].sudo().create({
                            # 'name': 'Insurance-'+line.move_name,
                            'move_type': 'entry',
                            'ref': 'Insurance-' + line.move_name,
                            'journal_id': int(insurance_journal),
                            'line_ids': [(0, 0, {
                                'name': 'Insurance Journal Entry AISP',
                                'account_id': record.partner_id.property_account_payable_id.id,
                                'credit': line.sale_line_ids.order_id.brac_insurance_amount,
                                'debit': 0,
                            }), (0, 0, {
                                'name': 'Insurance Journal Entry Expense',
                                'account_id': int(expense_account),
                                'debit': line.sale_line_ids.order_id.brac_insurance_amount,
                                'credit': 0,
                            })],
                        })


    def action_post(self):
        res = super().action_post()
        self._check_has_insurance_line()
        return res

    def action_view_insurance_journals(self):
        insurance_journal = self.env['ir.config_parameter'].sudo().get_param('insurance_premium.insurance_journal')
        data = self.env['account.move'].search(
            [('move_type', '=', 'entry'), ('journal_id', '=', int(insurance_journal)), ('ref', '=', self.display_name)])
        return {
            'name': 'JSS Journal Entries',
            'type': 'ir.actions.act_window',
            'res_model': 'account.move',
            'view_mode': 'tree,form',
            'domain': [('id', 'in', data.ids)],
            'context': {'default_type': 'entry'},
        }
