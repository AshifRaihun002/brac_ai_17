from odoo import models, fields, api, _
from datetime import timedelta

from odoo.exceptions import ValidationError


class InheritAccountMoveLine(models.Model):
    _inherit = 'account.move.line'

    is_jss_line = fields.Boolean(string='Is a JSS Line', default=False)
    has_edit_permission = fields.Boolean(string='Has Edit Permission', default=False,
                                         compute='_compute_has_edit_permission')

    def _compute_has_edit_permission(self):
        for rec in self:
            if rec.move_type != 'out_invoice':
                rec.has_edit_permission = True
            else:
                rec.has_edit_permission = self.env.user.has_group('joint_saving_scheme.group_edit_jss')


class InheritAccountPayment(models.Model):
    _inherit = 'account.payment'

    asc_id = fields.Many2one('misl.area.sales.center', string='Area Sales Center', related='partner_id.asc_id',
                             store=True)


class InheritAccountMove(models.Model):
    _inherit = 'account.move'
    jss_move_id = fields.Many2one('account.move', string='JSS Journal Entry')
    asc_id = fields.Many2one('misl.area.sales.center', string='Area Sales Center', related='partner_id.asc_id',
                             store=True)
    has_edit_permission = fields.Boolean(string='Has Edit Permission', default=False,
                                         compute='_compute_has_edit_permission')
    is_jss_move = fields.Boolean(string='Is JSS Move', default=False)
    jss_invoice_move_id = fields.Many2one('account.move', string='JSS Invoice Move')

    def button_cancel(self):
        payment_obj = self.env['account.payment']
        for rec in self:
            if rec.move_type == 'out_invoice':
                payment = payment_obj.search([('ref', '=', rec.name), ('state', '!=', 'cancel')])
                if payment.ids or (rec.payment_id and rec.payment_id.state != 'cancel') or (
                        rec.jss_move_id and rec.jss_move_id.state != 'cancel'):
                    raise ValidationError("Ensure all the payments and JSS are cancelled")
                else:
                    rec.write({'state': 'cancel'})
            else:
                rec.write({'state': 'cancel'})

    def action_register_payment(self):
        for rec in self:
            if rec.move_type == 'out_invoice':
                if rec.invoice_line_ids.sale_line_ids:
                    if rec.invoice_line_ids[0].sale_line_ids[0].order_id.state != 'sale':
                        raise ValidationError('Ensure Sale order is confirmed')
        return super().action_register_payment()

    @api.depends('move_type')
    def _compute_has_edit_permission(self):
        for rec in self:
            if rec.move_type != 'out_invoice':
                rec.has_edit_permission = self.env.user.has_group('account.group_account_invoice')
            else:
                rec.has_edit_permission = self.env.user.has_group('joint_saving_scheme.group_edit_jss')

    def _check_has_jss_line(self):
        for record in self:
            if (not record.jss_move_id.id or record.jss_move_id.state == 'cancel'):
                for line in record.line_ids:
                    if line.is_jss_line:
                        jss_journal = self.env['ir.config_parameter'].sudo().get_param(
                            'joint_saving_scheme.jss_journal')
                        expense_account = self.env['ir.config_parameter'].sudo().get_param(
                            'joint_saving_scheme.jss_expense_account')
                        payable_account = self.env['ir.config_parameter'].sudo().get_param(
                            'joint_saving_scheme.jss_payable_account')
                        if not (jss_journal and expense_account and payable_account):
                            raise ValidationError(
                                "Please set the JSS Journal and Expense Account in the JSS Configuration.")
                        # Journal Entry for Customer's Account
                        if len(line.sale_line_ids) == 1:
                            jss_move = self.env['account.move'].sudo().create({
                                'move_type': 'entry',
                                'ref': 'JSS-' + line.move_name + '-' + line.move_id.partner_id.display_name,
                                'journal_id': int(jss_journal),
                                'is_jss_move': True,
                                'jss_invoice_move_id': record.id,
                                'date': line.sale_line_ids[0].order_id.date_order,
                                'line_ids': [(0, 0, {
                                    'name': 'JSS-' + line.move_name + '-' + line.move_id.partner_id.display_name,
                                    'account_id': int(payable_account),
                                    'credit': line.sale_line_ids.order_id.brac_contribution_jss,
                                    'partner_id': line.partner_id.id,
                                    'debit': 0,
                                }), (0, 0, {
                                    'name': 'JSS-' + line.move_name + '-' + line.move_id.partner_id.display_name,
                                    'account_id': int(expense_account),
                                    'debit': line.sale_line_ids.order_id.brac_contribution_jss,
                                    'credit': 0,
                                }),
                                             (0, 0, {
                                                 'name': 'JSS-' + line.move_name + line.move_id.partner_id.display_name,
                                                 'account_id': line.account_id.id,
                                                 'debit': line.price_subtotal,
                                                 'credit': 0,
                                             }),
                                             (0, 0, {
                                                 'name': 'JSS-' + line.move_name + line.move_id.partner_id.display_name,
                                                 'partner_id': line.partner_id.id,
                                                 'account_id': int(payable_account),
                                                 'debit': 0,
                                                 'credit': line.price_subtotal,
                                             })
                                             ],
                            })
                            record.jss_move_id = jss_move.id
                            jss_move.action_post()

    def action_post(self):
        for rec in self:
            jss_moves = self.search([('jss_invoice_move_id', '=', rec.id),('state', '!=', 'cancel')])
            move_strs = jss_moves.mapped('name')
            if move_strs:
                raise ValidationError(f'JSS move(s) {", ".join(move_strs)} for invoice {rec.name} already posted.')
        self._check_has_jss_line()
        res = super().action_post()
        return res

    def action_view_jss_journals(self):
        # jss_journal = self.env['ir.config_parameter'].sudo().get_param('joint_saving_scheme.jss_journal')
        # journals = self.env['account.move'].search(
        #     [('move_type', '=', 'entry'), ('journal_id', '=', int(jss_journal)), ('ref', '=', self.display_name)])
        return {
            'name': 'JSS Journal Entries',
            'type': 'ir.actions.act_window',
            'res_model': 'account.move',
            'view_mode': 'tree,form',
            'domain': [('id', 'in', self.jss_move_id.ids)],
            'context': {'default_type': 'entry'},
        }
