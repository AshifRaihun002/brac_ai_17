# -*- coding: utf-8 -*-


from odoo import models, fields, api, _, Command

from odoo.exceptions import UserError, ValidationError

import logging


_logger = logging.getLogger(__name__)


class AdvanceManagement(models.Model):
    _name = 'brac.advance.management'
    _description = 'Advance'
    _inherit = ['mail.thread', 'mail.activity.mixin', 'image.mixin']

    name = fields.Char(string="Name", readonly=True, default='New', required=True, copy=False)
    aisp_id = fields.Many2one('res.partner', string="AISP", required=True, ondelete='restrict', tracking=True, domain=[('is_aisp', '=', True)])

    asc_id = fields.Many2one('misl.area.sales.center', string="Area Sales Center", related='aisp_id.asc_id')
    zone = fields.Many2one('misl.zone', string="Zone", related='asc_id.zone_id')
    region = fields.Many2one('misl.region', string="Region", related='asc_id.region_id')
    date_of_advance = fields.Date(string="Date of Advance", default=fields.Date.today(), required=True)
    advance_received = fields.Float(string="Advance received", required=True)
    account_id = fields.Many2one('account.account', string="Account", required=True)
    journal_id = fields.Many2one('account.journal', string="Payment Journal", required=True,
                                 domain=[('type', 'in', ['cash', 'bank'])])

    state = fields.Selection([('draft', 'Draft'), ('approved', 'Approved'), ('cancel', 'Cancel')],
                             string='State', readonly=True, default='draft', tracking=True)

    requisition_id = fields.Many2one('sales.requisition', string="Requisition", readonly=True)
    adjusted_amount = fields.Float(string="Adjusted Amount", readonly=True, compute='_compute_adjusted_amount', store=True)
    remaining_amount = fields.Float(string="Remaining Amount", readonly=True, compute='_compute_remaining_amount', store=True)
    adjustment_lines = fields.One2many('advance.adjustment', 'advance_id', readonly=True)
    move_id = fields.Many2one('account.move', string='Journal Entry', readonly=True)
    return_ids = fields.One2many('advance.return', 'advance_id', string='Returns', readonly=True)
    returned_amount = fields.Float(string="Returned Amount", compute='_compute_returned_amount', store=True)

    @api.depends('return_ids.return_amount', 'return_ids.state')
    def _compute_returned_amount(self):
        for advance in self:
            advance.returned_amount = sum(advance.return_ids.filtered(lambda r: r.state == 'confirmed').mapped('return_amount'))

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

    @api.depends('adjustment_lines.amount')
    def _compute_adjusted_amount(self):
        for rec in self:
            rec.adjusted_amount = sum(line.amount for line in rec.adjustment_lines)

    @api.depends('adjusted_amount', 'advance_received', 'returned_amount')
    def _compute_remaining_amount(self):
        for rec in self:
            rec.remaining_amount = rec.advance_received - rec.adjusted_amount - rec.returned_amount

    def confirm(self):
        for advance in self:
            if advance.state == 'draft':
                self.action_post_journal()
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

class AdvanceAdjustment(models.Model):
    _name = 'advance.adjustment'

    invoice_id = fields.Many2one('account.move', string='Invoice')
    invoice_state = fields.Selection(related='invoice_id.state', string='Invoice Status')
    sale_order_ids = fields.Many2many('sale.order', string='Sale Order')
    amount = fields.Float(string='Amount')
    advance_id = fields.Many2one('brac.advance.management', string='Advance')
    adjustment_date = fields.Date(string='Adjustment Date', default=fields.Date.today)


