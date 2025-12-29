# -*- coding: utf-8 -*-
from datetime import datetime

from odoo import fields, models, api, _
from odoo.exceptions import ValidationError, UserError


class BullStationTransfer(models.Model):
    _name = 'brac.bullstation.transfer'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'Brac Bull Station Transfer'
    _order = 'id desc'

    name = fields.Char(
        string='Name',
        default='New'
    )
    inisiator = fields.Many2one(
        comodel_name='res.users',
        string='Initiator',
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
    from_bullstation = fields.Many2one(
        comodel_name='bull.station',
        string='From Bull Station',
        required=True, tracking=True
    )
    to_bullstation = fields.Many2one(
        comodel_name='bull.station',
        string='To Bull Station',
        required=True, tracking=True
    )
    from_warehouse = fields.Many2one(
        comodel_name='stock.warehouse',
        string='From Warehouse',
        required=True, tracking=True
    )
    to_warehouse = fields.Many2one(
        comodel_name='stock.warehouse',
        string='To Warehouse',
        required=True, tracking=True
    )
    from_location = fields.Many2one(
        comodel_name='stock.location',
        string='From Location',
        required=True, tracking=True
    )
    to_location = fields.Many2one(
        comodel_name='stock.location',
        string='To Location',
        required=True, tracking=True
    )
    transfer_status = fields.Selection(
        [
            ('pending', 'Waiting For Transfer'),
            ('waiting', 'Waiting for Received'),
            ('full', 'Fully Received'),
            ('partial', 'Partially Received')
        ],
        string='Transfer Status', compute='_compute_transfer_status')
    line_ids = fields.One2many(
        comodel_name='brac.bullstation.transfer.product.line',
        inverse_name='transfer_id',
        string='Product Lines'
    )
    stage_id = fields.Many2one(
        "approval.line",
        "Approval Stage",
        copy=False, tracking=True,
        default=lambda self: self.env["approval.line"].search(
            [('config_id.approval_type', '=', 'bullstation_transfer')],
            order="sequence asc", limit=1
        )
    )
    history_ids = fields.One2many(
        comodel_name='bullstation.approval.history',
        inverse_name='transfer_id',
        string=_("Approval History")
    )

    picking_ids = fields.One2many(
        comodel_name='stock.picking',
        inverse_name='bull_transfer_id',
        string='Related Pickings'
    )

    picking_count = fields.Integer(
        string="Picking Count",
        compute='_compute_picking_count'
    )
    is_user_approver = fields.Boolean(
        string='Is User Approver',
        compute='_compute_is_user_approver',
        default=False
    )
    date = fields.Date(
        string='Date', tracking=True, default=lambda self: fields.Date.context_today(self)
    )

    inter_cost_center = fields.Boolean(string='Inter-Cost Center', default=False, tracking=True)
    is_transferred = fields.Boolean(string='Is Transferred', default=False, tracking=True)
    is_received = fields.Boolean(string='Is Received', default=False, tracking=True)


    def button_create_transfer(self):
        for rec in self:
            rec.is_transferred = True

    # debit_note_id = fields.Many2one('debit.note', string='Debit Note')
    # credit_note_id = fields.Many2one('credit.note', string='Credit Note')
    #
    # def create_credit_note(self, from_warehouse, to_warehouse):
    #     self.ensure_one()
    #     company = self.env.company
    #     default_journal = company.debit_note_journal_id
    #     default_from_account = company.debit_note_from_account_id
    #     default_to_account = company.debit_note_to_account_id
    #
    #     if not default_journal or not default_from_account or not default_to_account:
    #         raise UserError(_("Please configure Debit/Credit Note Journal and Accounts in Company Settings."))
    #
    #     credit_note = self.env['credit.note'].create({
    #         'note_type': 'inter_cost_center',
    #         'date': self.date,
    #         'from_analytic_account_id': from_warehouse.analytic_account_id.id,
    #         'to_analytic_account_id': to_warehouse.analytic_account_id.id,
    #         'journal_id': default_journal.id,
    #         'from_ho_account_id': default_from_account.id,
    #         'to_ho_account_id': default_to_account.id,
    #     })
    #
    #     credit_note.bull_station_transfer_id = self.id
    #     self.credit_note_id = credit_note.id
    #
    # def action_view_credit_note(self):
    #     self.ensure_one()
    #     return {
    #         'type': 'ir.actions.act_window',
    #         'name': 'Credit Note',
    #         'res_model': 'credit.note',
    #         'view_mode': 'tree,form',
    #         'domain': [('id', '=', self.credit_note_id.id)],
    #         'context': {'create': False, 'edit': False, 'delete': False},
    #     }

    @api.depends('stage_id.user_ids')
    def _compute_is_user_approver(self):
        for rec in self:
            has_approval_access = self.env.user in rec.stage_id.user_ids
            rec.is_user_approver = has_approval_access

    @api.depends('picking_ids')
    def _compute_picking_count(self):
        """Compute the number of pickings related to this transfer."""
        for transfer in self:
            transfer.picking_count = len(transfer.picking_ids)

    def action_view_pickings(self):
        """Returns an action to view related stock pickings."""
        return {
            'type': 'ir.actions.act_window',
            'name': 'Bull Station Transfer',
            'res_model': 'stock.picking',
            'view_mode': 'tree,form',
            'domain': [('id', 'in', self.picking_ids.ids)],
            'context': "{'create': False}"
        }

    @api.depends('line_ids')
    def _compute_transfer_status(self):
        """This status will be change in
        `pending` when Create ASC Transfer
        `waiting` when waiting for picking Received
        `full` when items product Received
        `partial` when some product Received
        """
        for record in self:
            if not record.line_ids:
                record.transfer_status = 'pending'
            else:
                line_statuses = {line.transfer_status for line in record.line_ids}
                if 'partial' in line_statuses:
                    record.transfer_status = 'partial'
                elif 'full' in line_statuses and len(line_statuses) == 1:
                    record.transfer_status = 'full'
                else:
                    record.transfer_status = 'waiting'

    def send_back_note(self):
        """Send back with note to the previous stage"""
        return {
            'type': 'ir.actions.act_window',
            'name': _('SendBack Note'),
            'res_model': 'bullstation.sent.back',
            'target': 'new',
            'view_mode': 'form',
            'view_type': 'form',
            'context': {
                'default_id': self.id,
            }
        }

    # def create_stock_picking(self):
    #     """Creates a stock picking and associates it with the ASC transfer lines."""
    #     self.ensure_one()
    #
    #     if not self.line_ids:
    #         raise UserError("No product lines to transfer. Please add products to proceed.")
    #
    #     if self.state != 'done':
    #         raise UserError("The transfer must be in 'Done' state to create a picking.")
    #
    #     picking_type = self.env['stock.picking.type'].search([
    #         ('code', '=', 'internal'),
    #         ('warehouse_id', '=', self.from_warehouse.id)
    #     ], limit=1)
    #
    #     if not picking_type:
    #         raise UserError(f"No internal picking type found for warehouse {self.from_warehouse.name}.")
    #
    #     # Create the picking
    #     picking = self.env['stock.picking'].create({
    #         'picking_type_id': picking_type.id,
    #         'location_id': self.from_location.id,
    #         'location_dest_id': self.to_location.id,
    #         'origin': self.name,
    #         'bull_transfer_id': self.id,
    #         'move_type': 'direct',
    #     })
    #
    #     # Create stock moves for each product line
    #     for line in self.line_ids:
    #         if line.product_qty <= 0:
    #             continue
    #
    #         move = self.env['stock.move'].create({
    #             'name': line.product_id.display_name,
    #             'product_id': line.product_id.id,
    #             'product_uom_qty': line.product_qty,
    #             'product_uom': line.product_uom.id,
    #             'picking_id': picking.id,
    #             'location_id': self.from_location.id,
    #             'location_dest_id': self.to_location.id,
    #             'bull_transfer_line_id': line.id,  # Link move to the line
    #         })
    #
    #         # Link move to the line
    #         line.write({'move_ids': [(4, move.id)]})
    #
    #     # Update the state of the transfer
    #     self.write({
    #         'state': 'done',
    #     })
    #     # self.create_credit_note(self.from_warehouse, self.to_warehouse)
    #
    #     return picking

    def create_stock_picking(self):
        self.ensure_one()

        if not self.line_ids:
            raise UserError("No product lines to transfer. Please add products to proceed.")

        if self.state != 'done':
            raise UserError("The transfer must be in 'Approved' state to create a picking.")

        picking_type_out = self.env['stock.picking.type'].sudo().search([
            ('code', '=', 'internal'),
            ('warehouse_id', '=', self.from_warehouse.id)
        ], limit=1)

        picking_type_in = self.env['stock.picking.type'].sudo().search([
            ('code', '=', 'internal'),
            ('warehouse_id', '=', self.to_warehouse.id)
        ], limit=1)

        if not picking_type_out or not picking_type_in:
            raise UserError("Missing internal picking types for the source or destination warehouse.")

        company = self.env.company
        adjustment_location = company.bull_station_adjustment_location_id
        if self.inter_cost_center:
            if not adjustment_location:
                raise UserError("Please configure the Bull Station Adjustment Location in the company settings.")

            move_lines_out = []
            for line in self.line_ids:
                move_lines_out.append((0, 0, {
                    'name': line.product_id.display_name,
                    'product_id': line.product_id.id,
                    'product_uom_qty': line.product_qty,
                    'price_unit': line.product_id.standard_price,
                    'product_uom': line.product_uom.id,
                    'location_id': self.from_location.id,
                    'location_dest_id': adjustment_location.id,
                    'bull_transfer_line_id': line.id,
                }))

            picking_out = self.env['stock.picking'].sudo().create({
                'move_ids_without_package': move_lines_out,
                'picking_type_id': picking_type_out.id,
                'location_id': self.from_location.id,
                'location_dest_id': adjustment_location.id,
                'origin': self.name,
                'scheduled_date': self.date,
                'bull_transfer_id': self.id,
            })

            # picking_out.sudo().with_context(force_period_date=self.date).button_validate()

            move_lines_in = []
            for line in self.line_ids:
                move_lines_in.append((0, 0, {
                    'name': line.to_product_id.display_name,
                    'product_id': line.to_product_id.id,
                    'product_uom_qty': line.product_qty,
                    'product_uom': line.product_uom.id,
                    'price_unit': line.product_id.standard_price,
                    'location_id': adjustment_location.id,
                    'location_dest_id': self.to_location.id,
                    'bull_transfer_line_id': line.id,
                }))

            picking_in = self.env['stock.picking'].sudo().create({
                'move_ids_without_package': move_lines_in,
                'picking_type_id': picking_type_in.id,
                'location_id': adjustment_location.id,
                'location_dest_id': self.to_location.id,
                'origin': self.name,
                'scheduled_date': self.date,
                'bull_transfer_id': self.id,
            })

            # picking_in.sudo().with_context(force_period_date=self.date).button_validate()

            self.message_post(
                body=_("Two internal transfers (%s, %s) have been created for the transfer: %s → Adjustment → %s.") % (
                    picking_out.name, picking_in.name, self.from_bullstation.name, self.to_bullstation.name
                )
            )

        else:
            picking = self.env['stock.picking'].sudo().create({
                'move_ids_without_package': [(0, 0, {
                    'name': line.product_id.display_name,
                    'product_id': line.product_id.id,
                    'product_uom_qty': line.product_qty,
                    'product_uom': line.product_uom.id,
                    'location_id': self.from_location.id,
                    'location_dest_id': self.to_location.id,
                    'bull_transfer_line_id': line.id,
                }) for line in self.line_ids],
                'picking_type_id': picking_type_out.id,
                'location_id': self.from_location.id,
                'location_dest_id': self.to_location.id,
                'origin': self.name,
                'scheduled_date': self.date,
                'bull_transfer_id': self.id,
            })

            self.message_post(body=_("The transfer has been completed. Picking: %s") % picking.name)


    def cancel_bullstation(self):
        """Cancel Bull Station Transfer with state change"""
        for record in self:
            record.write({'state': 'cancel'})

    def approve_bullstation(self):
        """Approve Bull Station Transfer with state change"""
        for record in self:
            # Validation: Check if the approval config exists
            # approval_config = self.env['approval.config'].sudo().search(
            #     [('model_id.model', '=', 'bullstation_transfer')], limit=1
            # )
            # if not approval_config:
            #     raise ValidationError(_("No Approval Data Added to Approval Config. Please Add Data to Proceed."))

            current_stage_sequence = record.stage_id.sequence

            # Find the next stage based on the current stage's sequence
            next_stages = self.env['approval.line'].sudo().search(
                [
                    ('config_id.approval_type', '=', 'bullstation_transfer'),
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
                self.env['bullstation.approval.history'].create(history_data)

            elif next_stage and self.env.user not in next_stage.user_ids:
                raise UserError(_("You are not allowed to approve this stage."))

            elif record.state == 'approval_pending':
                record.write({'state': 'done'})
                self.env['bullstation.approval.history'].create(history_data)
            elif not next_stage and self.env.user in record.stage_id.user_ids:
                record.write({'state': 'done'})
            else:
                raise ValidationError(_("No Approval Remaining"))

    @api.onchange('from_bullstation')
    def change_from_warehouse(self):
        """Change From Warehouse & From Location based on Bull Station"""
        self.from_warehouse = self.from_bullstation.warehouse_id
        self.from_location = self.from_bullstation.warehouse_id.lot_stock_id

    @api.onchange('to_bullstation')
    def change_to_warehouse(self):
        """Change To Warehouse & To Location based on Bull Station"""
        self.to_warehouse = self.to_bullstation.warehouse_id
        self.to_location = self.to_bullstation.warehouse_id.lot_stock_id

    @api.model
    def create(self, vals):
        # Generate the sequence number
        if vals.get('name', 'New') == 'New':
            requested_date = datetime.today().date()
            new_seq = self.env['ir.sequence'].next_by_code('brac.bullstation.transfer', requested_date) or 'New'
            # Add your custom string to the sequence number
            vals['name'] = new_seq
        # End generate the sequence number

        # Create the Bull Station Transfer record
        return super(BullStationTransfer, self).create(vals)

    def unlink(self):
        for record in self:
            if record.state != 'draft':
                raise UserError(_("You can only delete a Bull Station Transfer in draft state!"))

        return super(BullStationTransfer, self).unlink()


class BullStationTransferProductLine(models.Model):
    _name = 'brac.bullstation.transfer.product.line'
    _description = 'Brac Bull Station Transfer Product Line'

    transfer_id = fields.Many2one(
        comodel_name='brac.bullstation.transfer',
        string='Transfer'
    )
    product_id = fields.Many2one(
        comodel_name='product.product',
        string='Product',
        required=True
    )
    to_product_id = fields.Many2one(
        comodel_name='product.product',
        string='To Product',
        required=True
    )
    uom_category_id = fields.Many2one(
        comodel_name='uom.category',
        string='UoM Category',
        related='product_id.uom_id.category_id'
    )
    product_uom = fields.Many2one(
        comodel_name='uom.uom',
        related='product_id.uom_id',
        string='UOM',
        required=True
    )
    product_qty = fields.Float(
        string='Quantity',
        required=True
    )
    transfer_status = fields.Selection(
        [('pending', 'Pending'), ('full', 'Full'), ('partial', 'Partial')],
        default='pending', string='Transfer Status', compute='_compute_transfer_status'
    )

    hand_on_qty = fields.Float(
        string='On Hand Qty',
        default=1
    )

    move_ids = fields.One2many(
        comodel_name='stock.move',
        inverse_name='bull_transfer_line_id',
        string='Related Moves',
        readonly=True,
        help="Stock moves created for this line."
    )
    received_qty = fields.Float(
        string='Received Quantity',
        compute='_compute_received_qty',
        store=False,
        help="Quantity received at the destination location."
    )

    @api.depends('move_ids.move_line_ids.quantity')
    def _compute_received_qty(self):
        """Compute received quantity based on stock move lines."""
        for line in self:
            received_qty = 0.0
            for move in line.move_ids:
                if move.state == 'done':  # Ensure the move is completed
                    received_qty += sum(move_line.quantity for move_line in move.move_line_ids)
            line.received_qty = (received_qty / 2) if line.transfer_id.inter_cost_center else received_qty

    @api.depends('product_qty', 'received_qty')
    def _compute_transfer_status(self):
        """Compute transfer status based on product_qty and received_qty."""
        for line in self:
            if line.received_qty == line.product_qty:
                line.transfer_status = 'full'
            elif line.received_qty > 0:
                line.transfer_status = 'partial'
            else:
                line.transfer_status = 'pending'

    @api.onchange('product_id', 'product_qty', 'transfer_id.from_warehouse')
    def onchange_product_id(self):
        self.ensure_one()
        self.hand_on_qty = self.product_id.with_context(warehouse=self.transfer_id.from_warehouse.id).qty_available

    @api.onchange('product_id', 'uom_category_id')
    def onchange_uom(self):
        self.ensure_one()
        self.product_uom = self.uom_category_id.id


class BullStationApprovalHistory(models.Model):
    _name = 'bullstation.approval.history'
    _inherit = ['mail.thread', 'mail.activity.mixin', 'analytic.mixin']
    _description = _('CS Approval History')

    transfer_id = fields.Many2one(
        comodel_name='brac.bullstation.transfer',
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
        selection_add=[('bullstation_transfer', 'Bull Station Transfer')], ondelete={'bullstation_transfer': 'set default'}
    )


class SentBackWizard(models.TransientModel):
    _name = 'bullstation.sent.back'
    _description = 'Sent Back Wizard'

    note = fields.Text(string='Note')

    def send_back(self):
        bullstation_id = self.env.context.get('active_id')
        bullstation_obj = self.env['brac.bullstation.transfer'].browse(bullstation_id) if bullstation_id else None
        if not bullstation_id:
            raise ValidationError(
                _("No Bull Station Transfer associated with this record.")
            )

        current_stage_sequence = bullstation_obj.stage_id.sequence

        # Find the previous stage in the same approval config
        previous_stage = self.env['approval.line'].sudo().search(
            [
                ('config_id', '=', bullstation_obj.stage_id.config_id.id),
                ('sequence', '<', current_stage_sequence),
            ], order='sequence desc', limit=1
        )

        if previous_stage:
            # Update the stage_id of the bull station transfer to the previous stage
            # Log the send back action in approval history
            self.env['bullstation.approval.history'].create({
                'stage_id': bullstation_obj.stage_id.id,
                'user_id': self.env.user.id,
                'action_type': 'sent_back',
                'note': self.note,
                'transfer_id': bullstation_id
            })
            bullstation_obj.write({'stage_id': previous_stage.id})
        else:
            raise ValidationError(
                _("No previous stage found to send back.")
            )


class StockPicking(models.Model):
    _inherit = 'stock.picking'

    bull_transfer_id = fields.Many2one(
        comodel_name='brac.bullstation.transfer',
        string='Bull Transfer'
    )


class StockMove(models.Model):
    _inherit = 'stock.move'

    bull_transfer_line_id = fields.Many2one(
        comodel_name='brac.bullstation.transfer.product.line',
        string='Bull Transfer Line',
        help="The transfer line associated with this stock move."
    )
#
#
# class CreditNote(models.Model):
#     _inherit = 'credit.note'
#
#     bull_station_transfer_id = fields.Many2one(
#         comodel_name='brac.bullstation.transfer',
#         string='Bull Station Transfer'
#     )
#
#     def send_credit_note(self):
#         res = super(CreditNote, self).send_credit_note()
#         for rec in self:
#             if rec.bull_station_transfer_id and rec.debit_note_id:
#                 rec.debit_note_id.bull_station_transfer_id = rec.bull_station_transfer_id
#         return res
#
#
# class DebitNote(models.Model):
#     _inherit = 'debit.note'
#
#     bull_station_transfer_id = fields.Many2one(
#         comodel_name='brac.bullstation.transfer',
#         string='Bull Station Transfer'
#     )