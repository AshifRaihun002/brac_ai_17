# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from odoo.exceptions import UserError

import logging
_logger = logging.getLogger(__name__)


class SalesRequisition(models.Model):
    _name = 'demand.intent'
    _description = 'Sales Requisition'

    requisition_number = fields.Char(string="Requisition Number", required=True)
    aisp_id = fields.Many2one('res.partner', string="AISP", required=True, ondelete='cascade')
    zone_id = fields.Many2one('misl.zone', string="Zone", related='aisp_id.asc_id.zone_id', readonly=True)
    region_id = fields.Many2one('misl.region', string="Region", related='aisp_id.asc_id.region_id', readonly=True)
    asc_id = fields.Many2one('misl.area.sales.center', string="Area Sales Center", related='aisp_id.asc_id', readonly=True)
    product_name = fields.Char(string="Product Name", readonly=True)
    current_stock_received_qty = fields.Float(string="Current Stock Received Qty", readonly=True)
    product_id = fields.Many2one('product.product', string="Product", required=True)
    quantity = fields.Float(string="Quantity", required=True)
    state = fields.Selection([('draft', 'Draft'), ('approval_pending', 'Approval Pending'), ('approved', 'Approved')],
                            string='State', readonly=True, default='draft', tracking=True)
    approval_stage_id = fields.Many2one('approval.line', string="Approval Stage",
                                       domain="[('config_id.approval_type', '=', 'sales_requisition')]",
                                       readonly=True, default=lambda self: self.env['approval.line'].search([
                                           ('config_id.approval_type', '=', 'sales_requisition')
                                       ], order='sequence', limit=1).id,
                                       help="Current approval stage.")
    is_approved = fields.Boolean(string="Is Approved", readonly=True, default=False,
                                 help="Indicates if the approval process is fully approved.")

    def action_approve_stage(self):
        self.ensure_one()
        current_stage = self.approval_stage_id
        next_stage = self.env['approval.line'].search([
            ('config_id.approval_type', '=', 'sales_requisition'),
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
            'view_id': self.env.ref('approval_send_back.send_back_wizard_form').id,
            'target': 'new',
        }

    def sent_back(self, notes=''):
        self.ensure_one()
        current_stage = self.approval_stage_id
        previous_stage = self.env['approval.line'].search([
            ('config_id.approval_type', '=', 'sales_requisition'),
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
        self.env['approval.history'].sudo().create({
            'name': f"Approval moved from {from_stage.name} to {to_stage.name}",
            'date': fields.Datetime.now(),
            'from_stage_id': from_stage.id,
            'to_stage_id': to_stage.id,
            'user_id': self.env.user.id,
            'target_id': self.id,
            'notes': notes
        })