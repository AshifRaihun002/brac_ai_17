# -*- coding: utf-8 -*-


from odoo import models, fields, api, _

from odoo17.odoo.odoo.exceptions import UserError

import logging
_logger = logging.getLogger(__name__)

class AdvanceManagement(models.Model):
    _name = 'brac.advance.management'


    reference_code = fields.Char(string="System generated reference code")
    aisp_id = fields.Many2one('res.partner', string="AISP", required=True, ondelete='cascade')
    aisp_name = fields.Char(string="AISP name",related="aisp_id.name")
    # aisp_code = fields.Char(string="AISP code", related = "aisp_id.code")

    asc_id = fields.Many2one('misl.area.sales.center',string="Area Sales Center", related='aisp_id.asc_id')
    zone = fields.Many2one('misl.zone',string="Zone", related='asc_id.zone_id')
    region = fields.Many2one('misl.region',string="Region", related='asc_id.region_id')
    date_of_advance = fields.Date(string="Date of Advance", required=True)
    advance_received = fields.Float(string="Advance received", required=True)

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

    def action_approve_stage(self):
        self.ensure_one()
        current_stage = self.approval_stage_id
        next_stage = self.env['approval.line'].search([
            ('config_id.approval_type', '=', 'aisp_advance'),
            ('sequence', '>', current_stage.sequence)
        ], order='sequence', limit=1)
        if next_stage.is_final():
            self.approval_stage_id = next_stage.id
            self.is_approved = True
            self.state = 'approved'
        elif next_stage and self.env.user in next_stage.user_ids:
            self._log_approval_history(current_stage, next_stage)
            self.approval_stage_id = next_stage.id
            self.state = 'approval_pending'
        elif next_stage and not self.env.user in next_stage.user_ids:
            raise UserError("You are not allowed to approve this stage.")

    def action_send_back(self):
        return {
            'name': "Approval Send Back",
            'type': 'ir.actions.act_window',
            'view_type': 'form',
            'view_mode': 'form',
            'res_model': 'approval.send.back.wizard',
            'view_id': self.env.ref('aisp_advance.send_back_wizard_form').id,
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
        self.env['aisp_advance.approval.history'].sudo().create({
            'name': f"Approval moved from {from_stage.name} to {to_stage.name}",
            'date': fields.Datetime.now(),
            'from_stage_id': from_stage.id,
            'to_stage_id': to_stage.id,
            'user_id': self.env.user.id,
            'target_id': self.id,
            'notes': notes
        })


    def action_post(self):
        for adv in self:
            if adv.state == 'approved':
                company = self.env.company
                journal_id = self.env['account.journal'].search([('type', '=', 'bank'), ('company_id', '=', company.id)], limit=1).id
                line_debit = {
                    'name': _('Advance'),
                    'debit': adv.advance_received,
                    'credit': 0.0,
                    'account_id': company.bank_account_id.id,  # bank account
                }
                line_credit = {
                    'name': _('AISP Payable'),
                    'debit': 0.0,
                    'credit': adv.advance_received,
                    'account_id': adv.aisp_id.property_account_payable_id.id,  # AISP payable account
                }
                vals = {
                    'journal_id': journal_id,
                    'line_ids': [(0,0,line_debit), (0,0,line_credit)],
                    'narration': _('Advance for AISP: %s') % adv.reference_code,
                    'date': fields.Date.today(),
                    'company_id': company.id,
                }
                self.env['account.move'].sudo().create(vals)
                adv.state = 'posted'
                _logger.info('Advance: %s is posted for AISP: %s' % (adv.reference_code, adv.aisp_name))