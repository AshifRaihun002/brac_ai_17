from odoo import api, fields, models, _
from odoo.exceptions import ValidationError
from datetime import datetime


class ProcurementProcessLine(models.Model):
    _name = 'procurement.process.line'
    _description = 'Procurement process Line'

    pp_id = fields.Many2one(
        comodel_name='procurement.process',
        string="PP Reference",
        required=True,
        ondelete='cascade',
        index=True,
        copy=False
    )
    lot_number = fields.Char(
        string='Lot Number',
        readonly=True,
        compute='_compute_lot_number',
        store=True
    )
    # req_ids = fields.Many2many('purchase.requisition', string='Purchase Requisition')

    lot_number = fields.Char(string='Lot Number')
    product_id = fields.Many2one('product.product', string='Product', required=True, ondelete='restrict')
    product_uom_qty = fields.Float(string='Quantity', required=True)
    price_unit = fields.Float(string='Unit Price', compute='_compute_price_unit', required=True)
    uom_id = fields.Many2one('uom.uom', string='Unit of Measure', compute='_compute_uom_id', store=True)
    subtotal = fields.Float(string='Subtotal', compute='_compute_subtotal', store=True)
    budget_code = fields.Many2one('crossovered.budget', string='Budget Code', auto_join=True)
    remarks = fields.Text(translate=True)

    @api.depends('product_uom_qty', 'price_unit')
    def _compute_subtotal(self):
        for line in self:
            line.subtotal = line.product_uom_qty * line.price_unit

    @api.depends('product_id')
    def _compute_price_unit(self):
        for line in self:
            if line.product_id:
                line.price_unit = line.product_id.standard_price
            else:
                line.price_unit = 0.0

    @api.depends('product_id')
    def _compute_uom_id(self):
        for line in self:
            if line.product_id:
                line.uom_id = line.product_id.uom_id.id
            else:
                line.uom_id = False


class ProcurementProcessSchedule(models.Model):
    _name = 'procurement.process.delivery.schedule'
    _inherit = ['mail.thread']
    _description = 'Procurement Process Delivery Schedule'

    pp_id = fields.Many2one(
        comodel_name='procurement.process',
        string="PP Reference",
        required=True,
        ondelete='cascade',
        index=True,
        copy=False
    )
    product_id = fields.Many2one('product.product', string='Product', required=True, ondelete='restrict')
    delivery_qty = fields.Float(string='Delivery Quantity', required=True)
    receive_date = fields.Datetime(string='Receive Date', required=True)
    delivery_place = fields.Many2one('stock.location', string='Delivery Location', auto_join=True)
    source_location = fields.Many2one('stock.location', string='Source Location', auto_join=True)
    uom_id = fields.Many2one('uom.uom', string='Unit of Measure', compute='_compute_uom_id', store=True)

    @api.constrains('product_id', 'delivery_qty')
    def _check_product_and_qty(self):
        for schedule in self:
            pp_line = self.env['procurement.process.line'].search([
                ('pp_id', '=', schedule.pp_id.id),
                ('product_id', '=', schedule.product_id.id)
            ], limit=1)
            if not pp_line:
                raise ValidationError(_('The product %s is not listed in the PP lines.') % schedule.product_id.name)
            if schedule.delivery_qty > pp_line.product_uom_qty:
                raise ValidationError(_(
                    'The delivery quantity (%s) for product %s exceeds the available quantity (%s) in the RFQ line.'
                ) % (schedule.delivery_qty, schedule.product_id.name, pp_line.product_uom_qty))

    @api.depends('product_id')
    def _compute_uom_id(self):
        for line in self:
            if line.product_id:
                line.uom_id = line.product_id.uom_id.id
            else:
                line.uom_id = False


class ProcurementProcess(models.Model):
    _name = 'procurement.process'
    _inherit = ['mail.thread']
    _description = 'Procurement Process'

    name = fields.Char(string='Reference', required=True, copy=False, tracking=True, readonly=True, default='/')
    requisition_ids = fields.Many2many('purchase.requisition', string='Purchase Requisition', default=lambda self:self.env.context.get('requisition_ids'))
    requisition_line_ids = fields.One2many('purchase.requisition.line', 'process_id', string='Requisition Lines', domain="""[('requisition_id', 'in', requisition_ids)]""")
    lot_number = fields.Char(string='Lot Number')
    initiator = fields.Many2one('res.users', string='Initiator', auto_join=True, default=lambda self: self.env.user.id)

    department_name = fields.Many2one('hr.department', string='Department')

    state = fields.Selection([
        ('draft', "Draft"),
        ('confirm', "Confirm"),
        ('in_progress', "In Process"),
        ('lot_generated', "Lot Generated"),
        ('done', "Done"),
        ('cancel', "Cancel"),
    ], default='draft', string="State", tracking=True, required=True, readonly=True)

    procurement_method = fields.Selection([('quotation_method', 'Quotation Method'),
                                           ('framework_purchase', 'Framework Purchase'),
                                           ('direct_purchase', 'Direct Purchase'),
                                           ('ltm', 'LTM'),
                                           ('dp-ss', 'DP-SS'),
                                           ('otm', 'OTM'),
                                           ],
                                          string='Procurement Method', required=True)
    remarks = fields.Text(translate=True)

    line_ids = fields.One2many(
        comodel_name='procurement.process.line',
        inverse_name='pp_id',
        string="PP Line",
        copy=True, auto_join=True)

    delivery_schedule_ids = fields.One2many(
        comodel_name='procurement.process.delivery.schedule',
        inverse_name='pp_id',
        string="Delivery Schedules",
        copy=True, auto_join=True)

    pp_approval_history_ids = fields.One2many(
        comodel_name='pp.approval.history',
        inverse_name='pp_id',
        string="Approval History",
        copy=True, auto_join=True)

    last_lot_sequence = fields.Integer(string='Last Lot Number', default=0)

    @api.onchange('requisition_ids')
    def onchange_requisition_ids(self):
        self.ensure_one()
        if self.requisition_ids:
            requisition_line_ids = self.requisition_ids.line_ids.ids
            self.requisition_line_ids = [[6, 0, requisition_line_ids]]

        else:
            self.requisition_line_ids = [[6, 0, []]]

    @api.model
    def create(self, vals):
        # Generate the sequence number
        if vals.get('name', '/') == '/':
            requested_date = datetime.today().date()
            new_seq = self.env['ir.sequence'].next_by_code('procurement.process', requested_date) or '/'
            # Add your custom string to the sequence number
            custom_string = 'PP-'  # Example custom string
            vals['name'] = new_seq

        # Create the RFQ
        pp = super(ProcurementProcess, self).create(vals)

        # Log the creation in approval history
        # self.env['pp.approval.history'].create(
        #     {
        #         'action_type': 'create',
        #         'pp_id': pp.id,
        #         'from_stage': False,
        #         'to_stage': pp.stage_id.id,
        #         'user_id': self.env.user.id,
        #         'date': fields.Datetime.now()
        #     }
        # )
        return pp

    def head_approval(self):
        pass

    def add_product_line(self):
        self.line_ids.create({
            'pp_id': self.ids,
            'product_id': False,  # Default value or required initial value
            'product_uom_qty': 0,
            'uom_id': self.env['uom.uom'].search([], limit=1).id,
            'price_unit': 0,
        })

    @api.model
    def _default_product_id(self):
        return self.env['product.product'].search([], limit=1)

    # stage_id = fields.Many2one(
    #     "approval.config",
    #     "Approval Stage",
    #     copy=False,
    #     tracking=True,
    #     default=lambda self: self.env["approval.config"].search(
    #         [('approval_type', '=', 'procurement_process')],
    #         order="sequence asc",
    #         limit=1,
    #     ),
    # )
    # next_stage_id = fields.Many2one(
    #     related="stage_id.next_stage_id", string="Next Stage", store=True
    # )
    # user_can_approve = fields.Boolean(
    #     "Can Approve",
    #     default=False,
    #     compute="_compute_user_pp_can_approve",
    # )

    # @api.onchange("procurement_method")
    # def _onchange_stage_id(self):
    #     for rec in self:
    #         rec.stage_id = (
    #             self.env["approval.config"].search(
    #                 [('approval_type', '=', 'procurement_process')],
    #                 limit=1
    #             ).id
    #         )

    def action_approval_cancel(self):
        for records in self:
            if records.state == 'done':
                raise ValidationError("You cannot cancel Approval Data in 'Done' stage")
            records.state = 'cancel'

    def confirm(self):
        for record in self:
            if record:
                record.sudo().write({"state": "confirm"})
            else:
                raise ValidationError(
                    _("Invalid Fields: To Time \nReason: To Time field required to confirm your RFQ"))

    # def _compute_user_pp_can_approve(self):
    #     for records in self:
    #         if records.sudo().stage_id.self_approval:
    #             if self.env.user in records.stage_id.initiator_id:
    #                 records.sudo().user_can_approve = True
    #                 return
    #         else:
    #             current_sequence = records.stage_id.sequence
    #             next_stage = self.env['approval.config'].sudo().search(
    #                 [
    #                     ("sequence", ">", current_sequence),
    #                     ("approval_type", "=", 'procurement_process')
    #                 ],
    #                 order="sequence asc", limit=1
    #             )
    #
    #             if next_stage:
    #                 if self.env.user in next_stage.initiator_id:
    #                     records.sudo().user_can_approve = True
    #                 else:
    #                     records.sudo().user_can_approve = False
    #             else:
    #                 records.sudo().user_can_approve = False

    # def approve_pp(self):
    #     for record in self:
    #         if not record.line_ids:
    #             raise ValidationError(_("No products added to the PP. Please add products to proceed."))
    #         elif not self.env["approval.config"].search([("approval_type", "=", 'procurement_process')]):
    #             raise ValidationError(_("No Approval Data Added to Approval Config. Please Add Data to Proceed."))
    #
    #         current_stage_sequence = record.stage_id.sequence
    #         next_stage = self.env['approval.config'].sudo().search(
    #             [('approval_module', '=', 'procurement_process_approval_module'),
    #              ('approval_type', '=', 'procurement_process'),
    #              ('sequence', '>', current_stage_sequence),
    #              ],
    #             limit=1
    #         )
    #         history_data = {
    #             'action_type': 'approval',
    #             'pp_id': record.id,
    #             'from_stage': record.stage_id.id,
    #             'to_stage': next_stage.id,
    #             'user_id': self.env.user.id,
    #             'date': fields.Datetime.now()
    #         }
    #         if next_stage:
    #             final_stage = self.env["approval.config"].search(
    #                 [('approval_type', '=', 'procurement_process')],
    #                 order='sequence desc',
    #                 limit=1
    #             )
    #
    #             if next_stage == final_stage:
    #                 record.sudo().write({'state': 'done'})
    #                 self.env['pp.approval.history'].create(history_data)
    #
    #             else:
    #                 record.sudo().write({'state': 'in_progress'})
    #                 record.write({'stage_id': next_stage.id})
    #                 self.env['pp.approval.history'].create(history_data)

    # def action_next_stage_id(self):
    #     for rec in self:
    #         if not rec.stage_id.next_stage_id:
    #             raise ValidationError(
    #                 _("You have no further stage to move your approval process forward.")
    #             )
    #         rec.write({"stage_id": rec.stage_id.next_stage_id.id})
    #         rec._log_pp_approval_data()
    #         rec._compute_user_pp_can_approve()

    def action_previous_stage_id(self):
        for rec in self:
            if not rec.stage_id.previous_stage_id:
                raise ValidationError(
                    _("You have no previous stage to move your approval process backward.")
                )
            rec.write({"stage_id": rec.stage_id.previous_stage_id.id})
            rec._log_pp_approval_data()
            rec._compute_user_pp_can_approve()


    def action_generate_lot(self):
        lot_no = 'Lot' + str(self.last_lot_sequence + 1)
        procurement_line_vals = []
        for line in self.requisition_line_ids.filtered(lambda rl: rl.selected):
            if line.is_processed:
                raise ValidationError(
                    _("The line with product {} has already been processed and cannot be selected again.").format(
                        line.product_id.display_name))

            procurement_line_vals += [(0, 0, {
                'lot_number': lot_no,
                'product_id': line.product_id.id,
                'product_uom_qty': line.product_uom_qty,
                'uom_id': line.uom_id.id,
                'remarks': line.remarks,
            })]

            # Mark the line as processed
            line.is_processed = True

        self.line_ids = procurement_line_vals
        self.last_lot_sequence += 1

        # Deselect all lines
        for line in self.requisition_line_ids:
            line.selected = False
        # update status
        self.update({'state': 'lot_generated'})
    def reset_lot(self):
        # Remove all lines in procurement.process.line associated with this procurement process
        for rec in self:
            rec.line_ids.unlink()

            # Reset the 'is_processed' field to False for all lines in requisition_line_ids
            for line in rec.requisition_line_ids:
                line.is_processed = False

            # Optionally, you can also reset the last_lot_sequence if needed
            rec.last_lot_sequence = 0
        self.update({'state': 'confirm'})

    # def action_generate_rfq(self):
    #     for requisition in self:
    #         rfq = self.env['request.for.quotation'].create({
    #             # 'name': requisition.name,
    #             'initiator': requisition.initiator.id,
    #             'requisition_date': fields.Date.today(),
    #             'state': 'draft',
    #             'procurement_method': requisition.procurement_mathod,
    #         })
    #
    #         for line in requisition.line_ids:
    #             self.env['request.for.quotation.line'].create({
    #                 'product_id': line.product_id.id,
    #                 'product_uom_qty': line.product_uom_qty,
    #                 'price_unit': line.price_unit,
    #                 'rfq_id': rfq.id,
    #                 'lot_number': self._generate_lot_number(),
    #             })
    #
    #     return True

    def action_generate_rfq(self):
        # Loop through each procurement process
        for procurement in self:
            # Create the RFQ record
            rfq_name=self.env['ir.sequence'].next_by_code('request.for.quotation', datetime.today()) or '/'
            rfq = self.env['request.for.quotation'].create({
                'name': rfq_name,  # Set the name of the RFQ
                'initiator': procurement.initiator.id,  # Set the initiator
                'requisition_date': fields.Date.today(),  # Set the requisition date
                'state': 'draft',  # Initial state of the RFQ
                'procurement_method': procurement.procurement_method,  # Set the procurement method
                'procurement_id': procurement.id,  # Link to procurement process if necessary
            })

            # Loop through each procurement line and create corresponding RFQ lines
            for line in procurement.line_ids:
                self.env['request.for.quotation.line'].create({
                    'lot_number': line.lot_number,
                    'product_id': line.product_id.id,  # Product
                    'product_uom_qty': line.product_uom_qty,  # Quantity
                    'price_unit': line.price_unit,  # Unit price
                    'rfq_id': rfq.id,  # Link to the RFQ
                    'lot_number': line.lot_number,  # Lot number if applicable
                    'uom_id': line.uom_id.id,  # Unit of measure
                })

            # Optionally, log or return the RFQ
            return rfq


class PurchaseRequisitionLine(models.Model):
    _inherit = 'purchase.requisition.line'

    process_id = fields.Many2one('procurement.process', string='Procurement Process')

