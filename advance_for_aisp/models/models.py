# -*- coding: utf-8 -*-


from odoo import models, fields, api, _, Command

from odoo.exceptions import UserError, ValidationError

import logging

_logger = logging.getLogger(__name__)


class JSSConfiguration(models.TransientModel):
    _inherit = 'res.config.settings'

    advance_payable_account = fields.Many2one('account.account',
                                              string='Advance payable Account',
                                              domain=[
                                                  ('account_type', 'in', ('liability_current', 'liability_payable'))],
                                              config_parameter='advance_for_aisp.advance_payable_account',
                                              help='Payable account for Advance Management', )


class AdvanceManagement(models.Model):
    _name = 'brac.advance.management'
    _description = 'Advance'
    _order = 'id desc'
    _inherit = ['mail.thread', 'mail.activity.mixin', 'image.mixin']

    company_id = fields.Many2one('res.company', string='Company', default=lambda self: self.env.company.id)

    name = fields.Char(string="Name", readonly=True, default='New', required=True, copy=False)
    aisp_id = fields.Many2one('res.partner', string="AISP", required=True, ondelete='restrict', tracking=True,
                              domain=[('is_aisp', '=', True)])
    aisp_brac_id = fields.Char(string="AISP ID", related='aisp_id.aisp_id', store=True)
    asc_id = fields.Many2one('misl.area.sales.center', string="Area Sales Center(ASC)", compute='_compute_asc_id',
                             store=True)
    @api.depends('aisp_id')
    def _compute_asc_id(self):
        for rec in self:
            rec.asc_id = rec.aisp_id.asc_id

    zone = fields.Many2one('misl.zone', string="Zone", related='asc_id.zone_id', store=True)
    region = fields.Many2one('misl.region', string="Region", related='asc_id.region_id', store=True)
    date_of_advance = fields.Date(string="Date of Advance", default=fields.Date.today(), required=True)
    advance_received = fields.Float(string="Advance received", required=True)
    account_id = fields.Many2one('account.account', string="Account", required=True, store=True)
    journal_id = fields.Many2one('account.journal', string="Payment Journal", required=True,
                                 domain=[('type', 'in', ['cash', 'bank'])])

    state = fields.Selection([('draft', 'Draft'), ('approved', 'Approved'), ('paid', ''), ('cancel', 'Cancel')],
                             string='State', readonly=True, default='draft', tracking=True)

    requisition_id = fields.Many2one('sales.requisition', string="Requisition", readonly=True)
    adjusted_amount = fields.Float(string="Adjusted Amount", readonly=True, compute='_compute_adjusted_amount',
                                   store=True)
    remaining_amount = fields.Float(string="Remaining Balance", readonly=True, compute='_compute_remaining_amount',
                                    store=True)
    adjustment_lines = fields.One2many('advance.adjustment', 'advance_id', readonly=True)
    move_id = fields.Many2one('account.move', string='Journal Entry', readonly=True)
    return_ids = fields.One2many('advance.return', 'advance_id', string='Returns', readonly=True)
    returned_amount = fields.Float(string="Returned Amount", compute='_compute_returned_amount', store=True)
    invoice_count = fields.Integer(string="Invoice Count", compute='_compute_invoice_count')
    note = fields.Char(string="Remarks/Notes")
    is_admin = fields.Boolean(string='Is Admin', default=lambda self: self.env.user.has_group(
        'advance_for_aisp.group_advance_admin'), compute='_compute_has_edit_permission')

    def _compute_has_edit_permission(self):
        for rec in self:
            rec.is_admin = self.env.user.has_group('advance_for_aisp.group_advance_admin')

    def _compute_invoice_count(self):
        for rec in self:
            rec.invoice_count = len(rec.adjustment_lines.invoice_id)

    @api.depends('return_ids.return_amount', 'return_ids.state')
    def _compute_returned_amount(self):
        for advance in self:
            advance.returned_amount = sum(
                advance.return_ids.filtered(lambda r: r.state == 'confirmed').mapped('return_amount'))

    @api.model
    def create(self, vals):
        # if vals.get('reference_code', 'New') == 'New':
        vals['name'] = self.env['ir.sequence'].next_by_code('brac.advance') or 'New'
        return super(AdvanceManagement, self).create(vals)

    @api.onchange('aisp_id')
    def onchange_aisp(self):
        for rec in self:
            payable_account = self.env['ir.config_parameter'].sudo().get_param(
                'advance_for_aisp.advance_payable_account')
            if not payable_account:
                raise UserError(_('Please Provide Advance account in setting'))
            if rec.aisp_id:
                rec.account_id = int(payable_account)
            else:
                rec.account_id = False

    @api.depends('adjustment_lines.amount', 'adjustment_lines.invoice_state')
    def _compute_adjusted_amount(self):
        for rec in self:
            rec.adjusted_amount = sum(line.amount for line in rec.adjustment_lines if line.invoice_state == 'posted')

    @api.depends('adjusted_amount', 'advance_received', 'returned_amount')
    def _compute_remaining_amount(self):
        for rec in self:
            rec.remaining_amount = rec.advance_received - rec.adjusted_amount - rec.returned_amount

    def confirm(self):
        this_day = fields.datetime.today()
        for advance in self:
            if not advance.is_admin:
                if this_day.month > advance.date_of_advance.month or this_day.year > advance.date_of_advance.year:
                    raise ValidationError('You are not allowed for backdated entry')
            if advance.state == 'draft':
                advance.action_post_journal()
                advance.state = 'approved'

    def cancel(self):
        for advance in self:
            if advance.state == 'approved':
                if len(self.adjustment_lines) > 0 and 'posted' in self.adjustment_lines.mapped('invoice_state'):
                    raise ValidationError(_('This advance is already adjusted with invoices'))
            advance.state = 'cancel'

    def action_post_journal(self):
        for adv in self:
            company = self.env.company
            payable_account = self.env['ir.config_parameter'].sudo().get_param(
                'advance_for_aisp.advance_payable_account')
            if not payable_account:
                raise UserError(_('Please Provide Advance account in setting'))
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
                'account_id': int(payable_account),  # AISP payable account
                'partner_id': self.aisp_id.id,
                'is_advance_line': True
            }
            vals = {
                'journal_id': self.journal_id.id,
                'line_ids': [(0, 0, line_debit), (0, 0, line_credit)],
                'narration': _(f'Advance for AISP: {adv.name}'),
                'ref': adv.name,
                'date': adv.date_of_advance,
                'company_id': company.id,
                'advance_id': adv.id,
                'move_type': 'entry'
            }
            acc = self.env['account.move'].sudo().create(vals)
            acc.action_post()
            self.write({'move_id': acc.id})
            # adv.state = 'posted'
            _logger.info('Advance: %s is posted for AISP: %s' % (adv.name, adv.aisp_id.name))

    @api.constrains('advance_received')
    def check_advance_amount(self):
        for rec in self:
            if not rec.advance_received > 0:
                raise UserError(_("Advance received must be greater than 0."))

    def view_journal_entry(self):
        return {
            'name': 'Journal Entry',
            'type': 'ir.actions.act_window',
            'res_model': 'account.move',
            'view_mode': 'tree,form',
            'domain': [('advance_id', '=', self.id)],
            'context': {'create': False, 'edit': False},
        }

    def view_invoice(self):
        return {
            'name': 'Invoices',
            'type': 'ir.actions.act_window',
            'res_model': 'account.move',
            'view_mode': 'tree,form',
            'domain': [('id', 'in', self.adjustment_lines.invoice_id.ids)],
            'context': {'create': False, 'edit': False},
        }

    def view_returns(self):
        return {
            'name': 'Advance Returns',
            'type': 'ir.actions.act_window',
            'res_model': 'advance.return',
            'view_mode': 'tree,form',
            'domain': [('id', 'in', self.return_ids.ids)],
            'context': {'create': False, 'edit': False},
        }

    # def action_approve_stage(self):
    #     self.ensure_one()
    #     current_stage = self.approval_stage_id
    #     next_stage = self.env['approval.line'].search([
    #         ('config_id.approval_type', '=', 'aisp_advance'),
    #         ('sequence', '>', current_stage.sequence)
    #     ], order='sequence', limit=1)
    #     if next_stage and self.env.user in next_stage.user_ids:
    #         self._log_approval_history(current_stage, next_stage)
    #         self.approval_stage_id = next_stage.id
    #         self.state = 'approval_pending'
    #     elif next_stage and not self.env.user in next_stage.user_ids:
    #         raise UserError("You are not allowed to approve this stage.")
    #     else:
    #         self._log_approval_history(current_stage, next_stage)
    #         self.write({
    #             'is_approved': True,
    #             'state': 'approved'
    #         })
    #     # if next_stage.is_final():
    #     #     self.approval_stage_id = next_stage.id
    #     #     self.is_approved = True
    #     #     self.state = 'approved'
    #     # elif next_stage and self.env.user in next_stage.user_ids:
    #     #     self._log_approval_history(current_stage, next_stage)
    #     #     self.approval_stage_id = next_stage.id
    #     #     self.state = 'approval_pending'
    #     # elif next_stage and not self.env.user in next_stage.user_ids:
    #     #     raise UserError("You are not allowed to approve this stage.")
    #
    # def action_send_back(self):
    #     return {
    #         'name': "Approval Send Back",
    #         'type': 'ir.actions.act_window',
    #         'view_type': 'form',
    #         'view_mode': 'form',
    #         'res_model': 'approval.send.back.wizard',
    #         'view_id': self.env.ref('approval_send_back.send_back_wizard_form').id,
    #         'target': 'new',
    #     }
    #
    # def sent_back(self, notes=''):
    #     self.ensure_one()
    #     current_stage = self.approval_stage_id
    #     previous_stage = self.env['approval.line'].search([
    #         ('config_id.approval_type', '=', 'aisp_advance'),
    #         ('sequence', '<', current_stage.sequence)
    #     ], order='sequence DESC', limit=1)
    #     if not previous_stage:
    #         raise UserError(_("This is the first stage, you cannot send it back further."))
    #     if previous_stage and self.env.user in previous_stage.user_ids:
    #         self._log_approval_history(current_stage, previous_stage, notes=notes)
    #         self.approval_stage_id = previous_stage.id
    #         self.is_approved = False
    #         self.state = 'approval_pending'
    #     else:
    #         raise UserError(_("You are not allowed to send this record back to the previous stage."))
    #
    # def _log_approval_history(self, from_stage, to_stage, notes=''):
    #     self.env['advance.approval.history'].sudo().create({
    #         'name': f"Approval moved from {from_stage.name} to {to_stage.name}",
    #         'date': fields.Datetime.now(),
    #         'from_stage_id': from_stage.id,
    #         'to_stage_id': to_stage.id,
    #         'user_id': self.env.user.id,
    #         'advance_id': self.id,
    #         'notes': notes
    #     })


class AdvanceAdjustment(models.Model):
    _name = 'advance.adjustment'

    invoice_id = fields.Many2one('account.move', string='Invoice')
    invoice_state = fields.Selection(related='invoice_id.state', string='Invoice Status')
    sale_order_ids = fields.Many2many('sale.order', string='Sale Order')
    amount = fields.Float(string='Amount')
    advance_id = fields.Many2one('brac.advance.management', string='Advance')
    adjustment_date = fields.Date(string='Adjustment Date', default=fields.Date.today)
    aisp_id = fields.Many2one('res.partner', string="AISP", related='advance_id.aisp_id', store=True)
    aisp_brac_id = fields.Char(string="AISP ID", related='advance_id.aisp_brac_id', store=True)
    asc_id = fields.Many2one('misl.area.sales.center', string="Area Sales Center(ASC)", related='advance_id.asc_id',
                             store=True)
    zone_id = fields.Many2one('misl.zone', string="Zone", related='advance_id.zone', store=True)
    region_id = fields.Many2one('misl.region', string="Region", related='advance_id.region', store=True)
