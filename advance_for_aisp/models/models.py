# -*- coding: utf-8 -*-


from odoo import models, fields, api, _

from odoo.exceptions import UserError

import logging

_logger = logging.getLogger(__name__)


class AdvanceManagement(models.Model):
    _name = 'brac.advance.management'

    name = fields.Char(string="Name", readonly=True, default='New', required=True, copy=False)
    aisp_id = fields.Many2one('res.partner', string="AISP", required=True, ondelete='cascade')
    # aisp_code = fields.Char(string="AISP code", related = "aisp_id.code")

    asc_id = fields.Many2one('misl.area.sales.center', string="Area Sales Center", related='aisp_id.asc_id')
    zone = fields.Many2one('misl.zone', string="Zone", related='asc_id.zone_id')
    region = fields.Many2one('misl.region', string="Region", related='asc_id.region_id')
    date_of_advance = fields.Date(string="Date of Advance", default=fields.Date.today(), required=True)
    advance_received = fields.Float(string="Advance received", required=True)
    account_id = fields.Many2one('account.account', string="Account", required=True)
    journal_id = fields.Many2one('account.journal', string="Journal", required=True)

    # total_amount = fields.Float(string="Total Amount", required=True)
    # advance_due = fields.Float(string="Advance Due", required=True)
    # journal = fields.Many2one(comodel_name='account.journal', string="Journal", required=True)
    #
    # @api.onchange('aisp_id')
    # def _onchange_aisp_id(self):
    #     if self.aisp_id:
    #         self.aisp_code = self.aisp_id.code
    #         self.aisp_name = self.aisp_id.name

    state = fields.Selection([('draft', 'Draft'), ('approval_pending', 'Approval Pending'), ('approved', 'Approved')],
                             string='State', readonly=True, default='draft', tracking=True)
    approval_stage_id = fields.Many2one('approval.line', string="Approval Stage",
                                        domain="[('config_id.approval_type', '=', 'aisp_advance')]",
                                        readonly=True, default=lambda self: self.env['approval.line'].search([
            ('config_id.approval_type', '=', 'aisp_advance')
        ], order='sequence', limit=1).id,
                                        help="Current approval stage.")
    is_approved = fields.Boolean(string="Is Approved", readonly=True, default=False,
                                 help="Indicates if the advance process is fully approved.")
    approval_history_line_ids = fields.One2many('advance.approval.history', 'advance_id', string="Approval History")

    requisition_id = fields.Many2one('sales.requisition', string="Requisition", readonly=True)
    @api.model
    def create(self, vals):
        # if vals.get('reference_code', 'New') == 'New':
        vals['name'] = self.env['ir.sequence'].next_by_code('brac.advance') or 'New'
        return super(AdvanceManagement, self).create(vals)

    @api.onchange('aisp_id')
    def onchange_aisp(self):
        for rec in self:
            if rec.aisp_id:
                rec.account_id = self.aisp_id.property_account_payable_id
            else:
                rec.account_id = False

    def action_approve_stage(self):
        self.ensure_one()
        current_stage = self.approval_stage_id
        next_stage = self.env['approval.line'].search([
            ('config_id.approval_type', '=', 'aisp_advance'),
            ('sequence', '>', current_stage.sequence)
        ], order='sequence', limit=1)
        if next_stage and self.env.user in next_stage.user_ids:
            self._log_approval_history(current_stage, next_stage)
            self.approval_stage_id = next_stage.id
            self.state = 'approval_pending'
        elif next_stage and not self.env.user in next_stage.user_ids:
            raise UserError("You are not allowed to approve this stage.")
        else:
            self.action_post_journal()
            self._log_approval_history(current_stage, next_stage)
            self.write({
                'is_approved': True,
                'state': 'approved'
            })

    def action_send_back(self):
        return {
            'name': "Approval Send Back",
            'type': 'ir.actions.act_window',
            'view_type': 'form',
            'view_mode': 'form',
            'res_model': 'advance.send.back.wizard',
            'view_id': self.env.ref('advance_for_aisp.send_back_wizard_form_advance').id,
            'target': 'new',
        }

    def sent_back(self, notes=''):
        self.ensure_one()
        current_stage = self.approval_stage_id
        previous_stage = self.env['approval.line'].search([
            ('config_id.approval_type', '=', 'aisp_advance'),
            ('sequence', '<', current_stage.sequence)
        ], order='sequence DESC', limit=1)
        if not previous_stage:
            raise UserError(_("This is the first stage, you cannot send it back further."))
        if previous_stage and self.env.user in previous_stage.user_ids:
            self._log_approval_history(current_stage, previous_stage, notes=notes)
            self.approval_stage_id = previous_stage.id
            self.is_approved = False
            self.state = 'approval_pending'
        else:
            raise UserError(_("You are not allowed to send this record back to the previous stage."))

    def _log_approval_history(self, from_stage, to_stage, notes=''):
        self.env['advance.approval.history'].sudo().create({
            'name': f"Approval moved from {from_stage.name} to {to_stage.name}",
            'date': fields.Datetime.now(),
            'from_stage_id': from_stage.id,
            'to_stage_id': to_stage.id,
            'user_id': self.env.user.id,
            'advance_id': self.id,
            'notes': notes
        })

    def action_post_journal(self):
        for adv in self:
            company = self.env.company
            line_debit = {
                'name': _('Advance'),
                'debit': adv.advance_received,
                'credit': 0.0,
                'account_id': self.journal_id.default_account_id.id,  # bank account
                'partner_id': self.aisp_id.id,
                'is_advance_line': True
            }
            line_credit = {
                'name': _('AISP Payable'),
                'debit': 0.0,
                'credit': adv.advance_received,
                'account_id': adv.aisp_id.property_account_payable_id.id,  # AISP payable account
                'partner_id': self.aisp_id.id,
                'is_advance_line': True
            }
            vals = {
                'journal_id': self.journal_id.id,
                'line_ids': [(0, 0, line_debit), (0, 0, line_credit)],
                'narration': _(f'Advance for AISP: {adv.name}'),
                'ref': adv.name,
                'date': fields.Date.context_today(self),
                'company_id': company.id,
                'advance_id': adv.id,
                'move_type': 'entry'
            }
            acc = self.env['account.move'].sudo().create(vals)
            acc.action_post()
            # adv.state = 'posted'
            _logger.info('Advance: %s is posted for AISP: %s' % (adv.name, adv.aisp_id.name))

    @api.constrains('advance_received')
    def check_advance_amount(self):
        for rec in self:
            if not rec.advance_received > 0:
                raise UserError(_("Advance received must be greater than 0."))

    def view_journal_entry(self):
        return {
            'name': 'JSS Journal Entries',
            'type': 'ir.actions.act_window',
            'res_model': 'account.move',
            'view_mode': 'tree,form',
            'domain': [('advance_id', '=', self.id)],
            'context': {'create': False, 'edit': False},
        }


class AccountMove(models.Model):
    _inherit = 'account.move'

    advance_id = fields.Many2one('brac.advance.management', string='Advance Reference', readonly=True)

    def _compute_payments_widget_to_reconcile_info(self):
        for move in self:
            move.invoice_outstanding_credits_debits_widget = False
            move.invoice_has_outstanding = False

            if move.state != 'posted' \
                    or move.payment_state not in ('not_paid', 'partial') \
                    or not move.is_invoice(include_receipts=True):
                continue

            pay_term_lines = move.line_ids\
                .filtered(lambda line: line.account_id.account_type in ('asset_receivable', 'liability_payable'))

            domain = [
                ('account_id', 'in', pay_term_lines.account_id.ids),
                ('parent_state', '=', 'posted'),
                ('partner_id', '=', move.commercial_partner_id.id),
                ('reconciled', '=', False),
                '|', ('amount_residual', '!=', 0.0), ('amount_residual_currency', '!=', 0.0),
            ]

            payments_widget_vals = {'outstanding': True, 'content': [], 'move_id': move.id}

            if move.is_inbound():
                advance_line = ['|', '&', ('account_id', 'in', move.commercial_partner_id.property_account_payable_id.ids), ('is_advance_line', '=', True)]
                domain = advance_line + domain
                domain.append(('balance', '<', 0.0))
                payments_widget_vals['title'] = _('Outstanding credits')
            else:
                domain.append(('balance', '>', 0.0))
                payments_widget_vals['title'] = _('Outstanding debits')

            for line in self.env['account.move.line'].search(domain).filtered(lambda x: x.balance < 0.0 or x.is_advance_line):

                if line.currency_id == move.currency_id:
                    # Same foreign currency.
                    amount = abs(line.amount_residual_currency)
                else:
                    # Different foreign currencies.
                    amount = line.company_currency_id._convert(
                        abs(line.amount_residual),
                        move.currency_id,
                        move.company_id,
                        line.date,
                    )

                if move.currency_id.is_zero(amount):
                    continue

                payments_widget_vals['content'].append({
                    'journal_name': line.ref or line.move_id.name,
                    'amount': amount,
                    'currency_id': move.currency_id.id,
                    'id': line.id,
                    'move_id': line.move_id.id,
                    'date': fields.Date.to_string(line.date),
                    'account_payment_id': line.payment_id.id,
                })

            if not payments_widget_vals['content']:
                continue

            move.invoice_outstanding_credits_debits_widget = payments_widget_vals
            move.invoice_has_outstanding = True

    def js_assign_outstanding_line(self, line_id):
        ''' Called by the 'payment' widget to reconcile a suggested journal item to the present
        invoice.

        :param line_id: The id of the line to reconcile with the current invoice.
        '''
        self.ensure_one()
        reconciled_line = self.env['account.move.line'].browse(line_id)
        lines = self.env['account.move.line']
        if reconciled_line and reconciled_line[0].is_advance_line:

            lines += self.line_ids.filtered(lambda line: line.account_id == reconciled_line[0].partner_id.property_account_receivable_id and not line.reconciled)
            lines += reconciled_line

            if lines:

                # lines.action_reconcile()
                wizard = self.env['account.reconcile.wizard'].with_context(
                    active_model='account.move.line',
                    active_ids=lines.ids,
                ).new({'allow_partials': True})
                return wizard.reconcile()
        else:
            lines += self.line_ids.filtered(lambda line: line.account_id == lines[0].account_id and not line.reconciled)
        return lines.reconcile()


class AccountMoveLine(models.Model):
    _inherit = 'account.move.line'

    is_advance_line = fields.Boolean(string='Advance Line', default=False, readonly=True)
