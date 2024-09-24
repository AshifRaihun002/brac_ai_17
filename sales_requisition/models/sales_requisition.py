# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from odoo.exceptions import UserError

import logging

from odoo.exceptions import ValidationError

_logger = logging.getLogger(__name__)


class SalesRequisitionLine(models.Model):
    _name = 'sales.requisition.line'
    _description = 'Sales Requisition Line'

    requisition_id = fields.Many2one('sales.requisition', string="Requisition", required=True, ondelete='cascade')
    product_id = fields.Many2one('product.product', string="Product", required=True)
    # product_uom_qty = fields.Float(string="Quantity", required=True)
    product_qty = fields.Float('Quantity', digits='Product Unit of Measure', default=0.0, store=True, readonly=False,
                               required=True)
    product_uom_id = fields.Many2one('uom.uom', 'UoM', store=True, readonly=False)
    price_unit = fields.Float(string="Unit Price", digits='Product Price', store=True, readonly=True)
    price_subtotal = fields.Float(string="Subtotal", compute='_compute_subtotal', store=True)
    @api.depends('product_qty', 'product_id')
    def _compute_subtotal(self):
        for rec in self:
            rec.price_unit = rec.product_id.list_price
            rec.price_subtotal = rec.product_qty * rec.price_unit

    @api.onchange('product_id')
    def onchange_product_id(self):
        for rec in self:
            rec.product_uom_id = rec.product_id.uom_id.id if rec.product_id else False


class SalesRequisition(models.Model):
    _name = 'sales.requisition'
    _description = 'Sales Requisition'

    requisition_number = fields.Char(string="Requisition Number", readonly=True, default='New', required=True,
                                     copy=False)
    name = fields.Char(string="Requisition Name", readonly=True, default='New', required=True,
                       copy=False)
    aisp_id = fields.Many2one('res.partner', string="AISP", ondelete='cascade')
    asc_id = fields.Many2one('misl.area.sales.center', string="Area Sales Center",
                             required=True)
    zone_id = fields.Many2one('misl.zone', string="Zone", related='asc_id.zone_id', readonly=True)
    region_id = fields.Many2one('misl.region', string="Region", related='asc_id.region_id', readonly=True)
    requisition_date = fields.Date(string="Requisition Date", default=fields.Date.today(), required=True)
    received_amount = fields.Float(string="Received Amount", required=True)
    remaining_amount = fields.Float(string="Remaining Quantity", compute='_compute_remaining_quantity', store=True,
                                    readonly=True)
    bull_station_id = fields.Many2one('bull.station', string='Bull Station', required=True)
    total_amount = fields.Float(string="Total Amount", compute='_compute_total_amount', store=True, readonly=True)

    type = fields.Selection([('semen_requisition', 'Semen Requisition'),
                             ('material_saleable', 'Material Saleable'),
                             ('material_non_saleable', 'Material Non Saleable')],
                            string="Type", required=True, default='material', readonly=True)

    payment_type = fields.Selection([('cash', 'Cash'), ('credit', 'Credit'), ('none', 'None')], string="Payment Type",
                                    required=True,
                                    default='cash')
    state = fields.Selection([('draft', 'Draft'), ('approval_pending', 'Approval Pending'), ('approved', 'Approved'),
                              ('canceled', 'Canceled')],
                             string='State', readonly=True, default='draft', tracking=True)

    approval_stage_id = fields.Many2one('approval.line', string="Approval Stage",
                                        domain="[('config_id.approval_type', '=', type)]",
                                        readonly=True, default=lambda self: self.env['approval.line'].search([
            ('config_id.approval_type', '=', type)
        ], order='sequence', limit=1).id,
                                        help="Current approval stage.")

    is_approved = fields.Boolean(string="Is Approved", readonly=True, default=False,
                                 help="Indicates if the approval process is fully approved.")
    approval_history_line_ids = fields.One2many('sales.requisition.approval.history', 'req_id',
                                                string="Approval History")

    requisition_line_ids = fields.One2many('sales.requisition.line', 'requisition_id', string="Requisition Lines",
                                           copy=True, auto_join=True)
    requisition_month = fields.Selection([
        ('1', 'January'),
        ('2', 'February'),
        ('3', 'March'),
        ('4', 'April'),
        ('5', 'May'),
        ('6', 'June'),
        ('7', 'July'),
        ('8', 'August'),
        ('9', 'September'),
        ('10', 'October'),
        ('11', 'November'),
        ('12', 'December')
    ], string="Month", required=True, default=str(fields.Date.today().month))
    distribution_id = fields.Many2one('transfer.distribution', string="Distribute", readonly=True)
    company_id = fields.Many2one('res.company', string='Company', default=lambda self: self.env.company)


    @api.onchange('aisp_id')
    def _set_asc_id(self):
        if self.aisp_id:
            self.asc_id = self.aisp_id.asc_id.id

    @api.depends('requisition_line_ids.price_subtotal')
    def _compute_total_amount(self):
        self.total_amount = sum(line.price_subtotal for line in self.requisition_line_ids)
        # for record in self:
        #     record.total_amount = sum(
        #         line.product_id.lst_price * line.product_qty for line in record.requisition_line_ids)

    @api.model
    def create(self, vals):
        vals['requisition_number'] = self.env['ir.sequence'].next_by_code('sales.requisition.number') or 'New'
        vals['name'] = self.env['ir.sequence'].next_by_code('sales.requisition.name') or 'New'
        return super(SalesRequisition, self).create(vals)

    @api.onchange('type')
    def _onchange_type(self):
        if self.type == 'semen_requisition':
            self.payment_type = 'cash'
        elif self.type == 'material_non_saleable':
            self.payment_type = 'none'
        else:
            if self.payment_type == 'none':
                raise ValidationError("You can't select 'Saleable' material type with 'None' payment type")
        # if self.type == 'material' and self.material_type == 'non_saleable':
        #     # self.payment_type = fields.Selection(selection_add=[('none', 'None')])
        #     self.payment_type = 'none'
        # if self.type == 'material' and self.material_type == 'saleable' and self.payment_type == 'none':
        #     self.payment_type = 'cash'
        #     # raise ValidationError("You can't select 'Saleable' material type with 'None' payment type")

    def _check_is_valid_payment_type(self):
        if self.payment_type == 'none' and self.type == 'material_saleable':
            raise ValidationError("You can't select 'None' payment type with 'Material' type")

    @api.depends('total_amount', 'received_amount')
    def _compute_remaining_quantity(self):
        for record in self:
            record.remaining_amount = record.total_amount - record.received_amount

    def action_approve_stage(self):
        self.ensure_one()
        current_stage = self.approval_stage_id
        next_stage = self.env['approval.line'].search([
            ('config_id.approval_type', '=', self.type),
            ('sequence', '>', current_stage.sequence)
        ], order='sequence', limit=1)
        if next_stage and self.env.user in next_stage.user_ids:
            self._log_approval_history(current_stage, next_stage)
            self.approval_stage_id = next_stage.id
            self.state = 'approval_pending'
        elif next_stage and not self.env.user in next_stage.user_ids:
            raise UserError("You are not allowed to approve this stage.")
        else:
            self._log_approval_history(current_stage, next_stage)
            self.write({
                'is_approved': True,
                'state': 'approved'
            })

        # if next_stage.is_final():
        #     self.approval_stage_id = next_stage.id
        #     self._check_is_valid_payment_type()
        #     self.is_approved = True
        #     self.state = 'approved'
        # elif next_stage and self.env.user in next_stage.user_ids:
        #     self._log_approval_history(current_stage, next_stage)
        #     self.approval_stage_id = next_stage.id
        #     self.state = 'approval_pending'
        # elif next_stage and not self.env.user in next_stage.user_ids:
        #     raise UserError("You are not allowed to approve this stage.")

    def action_send_back(self):
        return {
            'name': "Approval Send Back",
            'type': 'ir.actions.act_window',
            'view_type': 'form',
            'view_mode': 'form',
            'res_model': 'requisition.send.back.wizard',
            'view_id': self.env.ref('sales_requisition.send_back_wizard_form_requisition').id,
            'target': 'new',
        }

    def sent_back(self, notes=''):
        self.ensure_one()
        current_stage = self.approval_stage_id
        previous_stage = self.env['approval.line'].search([
            ('config_id.approval_type', '=', self.type),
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
        self.env['sales.requisition.approval.history'].sudo().create({
            'name': f"Approval moved from {from_stage.name} to {to_stage.name}",
            'date': fields.Datetime.now(),
            'from_stage_id': from_stage.id,
            'to_stage_id': to_stage.id,
            'user_id': self.env.user.id,
            'req_id': self.id,
            'notes': notes
        })

    def action_generate_distribution(self):
        self.ensure_one()
        if self.state != 'approved':
            raise UserError(_("You can only generate a transfer from an approved requisition."))
        # if self.type != 'material_saleable':
        #     raise UserError(_("Only material saleable requisition can generate Internal transfer."))
        # Check if transfer is already generated
        if self.distribution_id:
            raise UserError(_("transfer has already been generated for this requisition."))
        # Prepare transfer order line data based on requisition lines
        transfer_lines = []
        for line in self.requisition_line_ids:
            transfer_lines.append((0, 0, {
                'name': line.product_id.name,
                'product_id': line.product_id.id,
                'product_uom_qty': line.product_qty,
                'demand_quantity': line.product_qty,
            }))
        # Create the transfer record
        picking_vals = {
            'partner_id': self.aisp_id.id,
            'asc_id': self.asc_id.id,
            'bull_station_id': self.bull_station_id.id,
            'distribution_line_ids': transfer_lines,
            'requisition_id': self.id,
            # 'origin': self.name,
            'request_date': fields.Datetime.now(),
        }
        transfer = self.env['transfer.distribution'].sudo().create(picking_vals)
        # Link the generated transfer to the requisition
        self.distribution_id = transfer.id
        return {
            'name': _('Transfer Distribution'),
            'view_type': 'form',
            'view_mode': 'form',
            'res_model': 'transfer.distribution',
            'type': 'ir.actions.act_window',
            'res_id': transfer.id,
        }
