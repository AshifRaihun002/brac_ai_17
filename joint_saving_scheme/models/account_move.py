from odoo import models, fields, api, _
from datetime import timedelta

from odoo.exceptions import ValidationError


class InheritAccountMoveLine(models.Model):
    _inherit = 'account.move.line'

    is_jss_line = fields.Boolean(string='Is a JSS Line', default=False)


class InheritAccountMove(models.Model):
    _inherit = 'account.move'

    def _check_has_jss_line(self):
        for record in self:
            for line in record.line_ids:
                if line.is_jss_line:
                    jss_journal = self.env['ir.config_parameter'].sudo().get_param('joint_saving_scheme.jss_journal')
                    expense_account = self.env['ir.config_parameter'].sudo().get_param(
                        'joint_saving_scheme.jss_expense_account')
                    if not (jss_journal and expense_account):
                        raise ValidationError(
                            "Please set the JSS Journal and Expense Account in the JSS Configuration.")
                    # Journal Entry for Customer's Account
                    if len(line.sale_line_ids) == 1:
                        self.env['account.move'].sudo().create({
                            'name': 'JSS-' + line.move_name,
                            'move_type': 'entry',
                            'ref': line.move_name,
                            'journal_id': int(jss_journal),
                            'line_ids': [(0, 0, {
                                'name': 'JSS Journal Entry AISP',
                                'account_id': record.partner_id.property_account_payable_id.id,
                                'credit': line.sale_line_ids.order_id.brac_contribution_jss,
                                'debit': 0,
                            }), (0, 0, {
                                'name': 'JSS Journal Entry Expense',
                                'account_id': int(expense_account),
                                'debit': line.sale_line_ids.order_id.brac_contribution_jss,
                                'credit': 0,
                            })],
                        })
                    # journal_entry.action_post()

    def action_post(self):
        res = super().action_post()
        self._check_has_jss_line()
        return res

    def action_view_jss_journals(self):
        jss_journal = self.env['ir.config_parameter'].sudo().get_param('joint_saving_scheme.jss_journal')
        journals = self.env['account.move'].search(
            [('move_type', '=', 'entry'), ('journal_id', '=', int(jss_journal)), ('ref', '=', self.display_name)])
        return {
            'name': 'JSS Journal Entries',
            'type': 'ir.actions.act_window',
            'res_model': 'account.move',
            'view_mode': 'tree,form',
            'domain': [('id', 'in', journals.ids)] if journals else ('id', 'in', []),
            'context': {'default_type': 'entry'},
        }
