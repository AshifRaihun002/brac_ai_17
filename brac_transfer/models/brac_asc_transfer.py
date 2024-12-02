# -*- coding: utf-8 -*-
from datetime import datetime

from odoo import fields, models, api, _
from odoo.exceptions import ValidationError, UserError


class ASCTransfer(models.Model):
    _name = 'brac.asc.transfer'
    _description = 'Brac ASC Transfer'
    _order = 'id desc'

    name = fields.Char(
        string='Name',
        default='New'
    )
    inisiator = fields.Many2one(
        comodel_name='res.users',
        string='Inisiator',
        default=lambda self: self.env.user,
    )
    state = fields.Selection([
        ('draft', "Draft"),
        ('approval_pending', "Approval Pending"),
        ('done', "Approved"),
        ('cancel', "Cancel"),
    ],
        default='draft', string="State", tracking=True
    )
    from_asc = fields.Many2one(
        comodel_name='misl.area.sales.center',
        string='From ASC',
        required=True
    )
    to_asc = fields.Many2one(
        comodel_name='misl.area.sales.center',
        string='To ASC',
        required=True
    )
    from_warehouse = fields.Many2one(
        comodel_name='stock.warehouse',
        string='From Warehouse',
        required=True
    )
    to_warehouse = fields.Many2one(
        comodel_name='stock.warehouse',
        string='To Warehouse',
        required=True
    )
    from_location = fields.Many2one(
        comodel_name='stock.location',
        string='From Location',
        required=True
    )
    to_location = fields.Many2one(
        comodel_name='stock.location',
        string='To Location',
        required=True
    )
    transfer_status = fields.Selection(
        [('pending', 'Pending'), ('full', 'Full'), ('partial', 'Partial')],
        string='Transfer Status', compute='_compute_transfer_status')
    line_ids = fields.One2many(
        comodel_name='brac.asc.transfer.product.line',
        inverse_name='transfer_id',
        string='Product Lines'
    )
    approval_config_id = fields.Many2one(
        'approval.config', string='Approval TOA',
        domain="[('approval_type', '=', 'asc_transfer')]"
    )
    stage_id = fields.Many2one(
        "approval.line",
        "Approval Stage",
        domain="[('config_id', '=', approval_config_id), ('config_id', '!=', False)]",
        copy=False, tracking=True,
    )
    history_ids = fields.One2many(
        comodel_name='asc.approval.history',
        inverse_name='transfer_id',
        string=_("Approval History")
    )

    @api.depends('line_ids')
    def _compute_transfer_status(self):
        """This status will be change in
        `pending` when Create ASC Transfer
        `full` when all product transfer
        `partial` when some product transfer
        """
        for record in self:
            if record.line_ids:
                if all(line.transfer_status == 'full' for line in record.line_ids):
                    record.transfer_status = 'full'
                elif any(line.transfer_status == 'partial' for line in record.line_ids):
                    record.transfer_status = 'partial'
                else:
                    record.transfer_status = 'pending'
            else:
                record.transfer_status = 'pending'

    def send_back_note(self):
        """Send back with note to the previous stage"""
        return {
            'type': 'ir.actions.act_window',
            'name': _('SendBack Note'),
            'res_model': 'asc.sent.back',
            'target': 'new',
            'view_mode': 'form',
            'view_type': 'form',
            'context': {
                'default_id': self.id,
            }
        }

    def approve_asc(self):
        """Approve ASC Transfer with state change"""
        for record in self:
            # Validation: Check if the approval config exists
            approval_config = record.approval_config_id
            if not approval_config:
                raise ValidationError(_("No Approval Data Added to Approval Config. Please Add Data to Proceed."))

            current_stage_sequence = record.stage_id.sequence

            # Find the next stage based on the current stage's sequence
            next_stages = self.env['approval.line'].sudo().search(
                [
                    ('config_id', '=', approval_config.id),
                    ('sequence', '>', current_stage_sequence),
                ],
                order='sequence asc',
            )
            next_stage = next_stages[0] if next_stages else next_stages
            has_next_stage = True if len(next_stages) == 1 else False

            # Prepare history data
            history_data = {
                'action_type': 'authorized',
                'transfer_id': record.id,
                'stage_id': record.stage_id.id,
                'user_id': self.env.user.id
            }

            if next_stage and self.env.user in record.stage_id.user_ids:
                # Move to the next stage and mark state as approval_pending
                record.write({'stage_id': next_stage.id, 'state': 'approval_pending'})
                self.env['asc.approval.history'].create(history_data)
                #
                # # Send email if configured to do so
                # if next_stage.is_email_send:
                #     self.action_send_email()

            elif next_stage and self.env.user not in next_stage.user_ids:
                raise UserError(_("You are not allowed to approve this stage."))

            elif record.state == 'approval_pending':
                record.write({'state': 'done'})
                self.env['asc.approval.history'].create(history_data)
            else:
                raise ValidationError(_("No Approval Remaining"))

    @api.onchange('approval_config_id')
    def onchange_approval_config_id(self):
        """Approval Config Change based on Approval Config"""
        for rec in self:
            if rec.approval_config_id:
                rec.stage_id = self.env["approval.line"].search([
                    ('config_id', '=', rec.approval_config_id.id)
                ], limit=1).id

    @api.onchange('from_asc')
    def change_from_warehouse(self):
        """Change From Warehouse & From Location based on ASC"""
        self.from_warehouse = self.from_asc.warehouse_id
        self.from_location = self.from_asc.warehouse_id.lot_stock_id

    @api.onchange('to_asc')
    def change_to_warehouse(self):
        """Change To Warehouse & To Location based on ASC"""
        self.to_warehouse = self.to_asc.warehouse_id
        self.to_location = self.to_asc.warehouse_id.lot_stock_id

    @api.model
    def create(self, vals):
        # Generate the sequence number
        if vals.get('name', 'New') == 'New':
            requested_date = datetime.today().date()
            new_seq = self.env['ir.sequence'].next_by_code('brac.asc.transfer', requested_date) or 'New'
            # Add your custom string to the sequence number
            vals['name'] = new_seq
        # End generate the sequence number

        # Create the ASC Transfer record
        return super(ASCTransfer, self).create(vals)


class ASCTransferProductLine(models.Model):
    _name = 'brac.asc.transfer.product.line'
    _description = 'Brac ASC Transfer Product Line'

    transfer_id = fields.Many2one(
        comodel_name='brac.asc.transfer',
        string='Transfer'
    )
    product_id = fields.Many2one(
        comodel_name='product.product',
        string='Product',
        required=True
    )
    uom_category_id = fields.Many2one(
        comodel_name='uom.category',
        string='UoM Category',
        related='product_id.uom_id.category_id'
    )
    product_uom = fields.Many2one(
        comodel_name='uom.uom',
        string='UOM',
        required=True
    )
    product_qty = fields.Float(
        string='Quantity',
        required=True
    )
    transfer_status = fields.Selection(
        [('pending', 'Pending'), ('full', 'Full'), ('partial', 'Partial')],
        default='pending', string='Transfer Status'
    )

    hand_on_qty = fields.Float(
        string='On Hand Qty',
        default=1
    )

    @api.onchange('product_id', 'product_qty', 'transfer_id.from_warehouse')
    def onchange_product_id(self):
        self.ensure_one()
        self.hand_on_qty = self.product_id.with_context(warehouse=self.transfer_id.from_warehouse.id).qty_available

    @api.onchange('product_id', 'uom_category_id')
    def onchange_uom(self):
        self.ensure_one()
        self.product_uom = self.uom_category_id.id


class ASCApprovalHistory(models.Model):
    _name = 'asc.approval.history'
    _inherit = ['mail.thread', 'mail.activity.mixin', 'analytic.mixin']
    _description = _('CS Approval History')

    transfer_id = fields.Many2one(
        comodel_name='brac.asc.transfer',
        string='Transfer'
    )
    stage_id = fields.Many2one('approval.line', string=_('Approval Stage'))
    user_id = fields.Many2one('res.users', _('Action Taken By'), default=lambda self: self.env.user)
    action_type = fields.Selection(
        [
            ('create', 'Create'),
            ('authorized', 'Authorized'),
            ('sent_back', 'Sent Back')
        ],
        required=True
    )
    note = fields.Text('Note', translate=True)


class ApprovalLine(models.Model):
    _inherit = 'approval.config'

    approval_type = fields.Selection(
        selection_add=[('asc_transfer', 'ASC Transfer')], ondelete={'asc_transfer': 'set default'}
    )


class SentBackWizard(models.TransientModel):
    _name = 'asc.sent.back'
    _description = 'Sent Back Wizard'

    note = fields.Text(string='Note')

    def send_back(self):
        asc_id = self.env.context.get('active_id')
        asc_obj = self.env['brac.asc.transfer'].browse(asc_id) if asc_id else None
        if not asc_id:
            raise ValidationError(
                _("No ASC Transfer associated with this record.")
            )

        current_stage_sequence = asc_obj.stage_id.sequence

        # Find the previous stage in the same approval config
        previous_stage = self.env['approval.line'].sudo().search(
            [
                ('config_id', '=', asc_obj.stage_id.config_id.id),
                ('sequence', '<', current_stage_sequence),
            ], order='sequence desc', limit=1
        )

        if previous_stage:
            # Update the stage_id of the asc transfer to the previous stage
            # Log the send back action in approval history
            self.env['asc.approval.history'].create({
                'stage_id': asc_obj.stage_id.id,
                'user_id': self.env.user.id,
                'action_type': 'sent_back',
                'note': self.note,
                'transfer_id': asc_id
            })
            asc_obj.write({'stage_id': previous_stage.id})
        else:
            raise ValidationError(
                _("No previous stage found to send back.")
            )
