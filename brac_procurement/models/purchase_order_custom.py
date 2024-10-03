import re
from odoo import api, fields, models, SUPERUSER_ID, _
from odoo.exceptions import ValidationError
from odoo.exceptions import UserError
from datetime import datetime
from markupsafe import Markup


class PurchaseOrder(models.Model):
    _inherit = 'purchase.order'
    _description = 'Purchase Order Modification For Brac'

    procurement_method = fields.Selection([
        ('quotation_method', 'Quotation Method'),
        ('framework_purchase', 'Framework Purchase'),
        ('direct_purchase', 'Direct Purchase'),
        ('ltm', 'LTM'),
        ('dp-ss', 'DP-SS'),
        ('otm', 'OTM'),
        ],
        string='Procurement Method', tracking=True, required=True
    )

    purchase_type = fields.Selection(
        [('local', 'Local'),
         ('central', 'Central')],
        string='Purchase Type',
        default='local',
        required=True
    )

    delivery_days = fields.Integer(string="Delivery Days", store=True)
    payment_days = fields.Integer(string="Payment Days", store=True)
    delivery_place = fields.Char(string="Delivery Place", store=True)
    company_person_id = fields.Many2one('hr.employee', string='Company Contract Person', tracking=True, store=True)
    rfq_id = fields.Many2one('request.for.quotation', string='RFQ ID', store=True, tracking=True)
    price_history_ids = fields.One2many(
        'purchase.order.line.price.history',
        'po_id',
        string='Price History'
    )

    period_type = fields.Selection([
        ('days', "Days"),
        ('months', "Months"),
        ('years', "Years"),
    ], default='days', string="Period", tracking=True, required=False, readonly=False)

    terms_and_condition_id = fields.Many2one(
        'po.terms.condition', string="Purchase Terms & Condition", store=True, tracking=True
    )
    description = fields.Html(string='Description', store=True)

    po_approval_history_ids = fields.One2many(
        comodel_name='po.approval.history',
        inverse_name='po_id',
        string="Approval History",
        copy=True, auto_join=True
    )

    # delivery_schedule_ids = fields.One2many('purchase.delivery.schedule', 'order_line_id', string="Delivery Schedules")

    delivery_schedule_ids = fields.One2many(
        comodel_name='purchase.delivery.schedule',
        inverse_name='purchase_id',
        string="Delivery Schedules",
        copy=True, auto_join=True)

    stage_id = fields.Many2one(
        "approval.line",
        "Approval Stage",
        copy=False,
        tracking=True,
        default=lambda self: self.env["approval.line"].search(
            [('config_id.approval_type', '=', 'po')],
            order="sequence asc",
            limit=1,
        ),
    )
    # has_rfq_id = fields.Boolean(string='Has RFQ', default=False)
    #
    # # rfq_zero = fields.Boolean(compute='_compute_rfq_zero', string='RFQ Zero', default=False)
    # #

    title = fields.Text(string="Title")
    body = fields.Text(string="Message body")

    copy_from_rfq = fields.Boolean(string="Same As RFQ", default=False, tracking=True)

    """HTML template replace with dynamic value and make table"""

    def _get_field_value(self, obj, field_path):
        """
        Traverse and get field values even for nested relational fields like
        `line_ids.product_id.name`.
        """
        fields_chain = field_path.split('.')
        current_value = obj

        for field_name in fields_chain:
            if isinstance(current_value, models.Model):
                # Handle One2many and Many2many fields
                if hasattr(current_value, field_name):
                    next_value = getattr(current_value, field_name)
                    if isinstance(next_value, (list, models.Model)):
                        if len(next_value) > 0 and isinstance(next_value[0], models.Model):
                            # If the field is a One2many or Many2many relation, recursively get the value
                            current_value = ', '.join([
                                str(self._get_field_value(record,
                                                          '.'.join(fields_chain[fields_chain.index(field_name) + 1:])))
                                for record in next_value
                            ])
                            break
                        else:
                            # Handle non-model list fields, if necessary
                            current_value = ', '.join(map(str, next_value))
                    else:
                        current_value = next_value
                else:
                    current_value = ''
                    break
            elif hasattr(current_value, field_name):
                current_value = getattr(current_value, field_name)
            else:
                current_value = ''
                break

        return current_value

    @api.onchange('terms_and_condition_id')
    def update_description(self):
        """Method to extract placeholders, find corresponding field values, and replace them."""
        for record in self:
            template_string = record.terms_and_condition_id.purchase_terms_condition or ""

            # Find all placeholders of the form {{object.field_name}} in the template
            placeholders = re.findall(r'{{\s*object\.(.*?)\s*}}', template_string)

            # Iterate over placeholders and replace them with corresponding field values
            for placeholder in placeholders:
                field_value = self._get_field_value(record, placeholder)

                # Replace the placeholder with the actual field value
                template_string = template_string.replace(
                    f'{{{{object.{placeholder}}}}}', str(field_value)
                )
            # Save the rendered template to the 'rendered_template' field
            record.description = template_string

    """HTML template replace with dynamic value"""

    def create(self, vals):
        # Call the parent's create method to handle default behavior (including sequence generation)
        po = super(PurchaseOrder, self).create(vals)

        # Custom logic: If the 'copy_from_requisition' flag is set, copy the delivery schedules from the requisition
        if po.copy_from_rfq:
            po.action_copy_from_rfq()
        elif not po.copy_from_rfq:
            po.delivery_schedule_ids.unlink()

        return po

    def write(self, vals):
        result = super(PurchaseOrder, self).write(vals)

        # Check if the 'copy_from_requisition' field has been updated
        if 'copy_from_rfq' in vals:
            is_copy = vals['copy_from_rfq']
            if is_copy:
                self.action_copy_from_rfq()
            else:
                self.delivery_schedule_ids.unlink()

        return result

    def approve_po(self):
        for record in self:
            # Validation: Check if there are any product lines in the requisition
            if not record.order_line:
                raise ValidationError(
                    _("No products added to the Framework Agreement. Please add products to proceed."))

            # Validation: Check if the approval config exists
            approval_config = self.env["approval.config"].search([("approval_type", "=", 'po')], limit=1)
            if not approval_config:
                raise ValidationError(_("No Approval Data Added to Approval Config. Please Add Data to Proceed."))

            current_stage_sequence = record.stage_id.sequence

            # Find the next stage based on the current stage's sequence
            next_stage = self.env['approval.line'].sudo().search(
                [
                    ('config_id', '=', approval_config.id),
                    ('sequence', '>', current_stage_sequence),
                ],
                order='sequence asc',  # Ensure it's ascending to get the immediate next stage
                limit=1
            )

            # Prepare history data
            history_data = {
                'action_type': 'authorized',
                'po_id': record.id,
                'stage_id': record.stage_id.id,
                'user_id': self.env.user.id,
                'date': fields.Datetime.now()
            }

            if next_stage:
                # Check if the next stage is the final stage
                final_stage = approval_config.approval_line_ids.filtered(lambda line: line.is_final())

                # If the next stage is the final stage, call `button_confirm` instead of just writing the state
                record.write({'stage_id': next_stage.id})
                record.order_line.state = 'draft'
                # if next_stage == final_stage:
                #     record.button_confirm()  # Call the parent class method for final approval
                # else:
                #     # If not final, move to the next stage
                #     record.write({'stage_id': next_stage.id, 'state': 'draft'})

                # Create the approval history record
                self.env['po.approval.history'].create(history_data)
            elif record.state == 'draft':
                # Call the parent class's button_confirm method if there's no next stage and it's in draft state
                record.button_confirm()

                # Create the approval history record
                self.env['po.approval.history'].create(history_data)
            else:
                # If no next stage, raise an error (this should technically not happen)
                raise ValidationError(_("No Approval Remaining"))

    def send_back_note(self):
        return {
            'type': 'ir.actions.act_window',
            'name': _('Send Back Note'),
            'res_model': 'sent.back.wizard.po',  # The wizard model name remains the same
            'target': 'new',
            'view_mode': 'form',
            'view_type': 'form',
            'context': {
                # 'default_model_name': self._name,  # Pass the model name dynamically
                'po_id': self.id,  # Pass the current record ID dynamically
            },
        }

    # def button_confirm(self):
    #     # Call super to ensure base functionality runs, but prevent automatic picking creation for lines with schedules
    #     res = super(PurchaseOrder, self.with_context(skip_picking=True)).button_confirm()
    #
    #     # Process order lines to create pickings manually based on delivery schedules
    #     for order in self:
    #         for line in order.order_line:
    #             if line.delivery_schedule_ids:
    #                 # If delivery schedules exist, create a picking for each delivery schedule
    #                 for schedule in line.delivery_schedule_ids:
    #                     picking_vals = {
    #                         'partner_id': order.partner_id.id,
    #                         'picking_type_id': order.picking_type_id.id,
    #                         'location_dest_id': schedule.delivery_place.lot_stock_id.id,
    #                         'location_id': order.partner_id.property_stock_supplier.id,
    #                         'scheduled_date': schedule.date,
    #                         'origin': order.name,
    #                         'move_ids': [(0, 0, {
    #                             'product_id': line.product_id.id,
    #                             'name': line.name,
    #                             'product_uom_qty': schedule.quantity,
    #                             'product_uom': line.product_uom.id,
    #                             'date': schedule.date,
    #                             'location_id': order.partner_id.property_stock_supplier.id,
    #                             'location_dest_id': schedule.delivery_place.lot_stock_id.id,
    #                             'purchase_line_id': line.id,
    #                         })]
    #                     }
    #                     # Create a picking for each delivery schedule
    #                     self.env['stock.picking'].create(picking_vals)
    #
    #             else:
    #                 # If no delivery schedules exist, fall back to normal picking creation
    #                 picking_vals = {
    #                     'partner_id': order.partner_id.id,
    #                     'picking_type_id': order.picking_type_id.id,
    #                     'location_dest_id': order._get_destination_location(),
    #                     'location_id': order.partner_id.property_stock_supplier.id,
    #                     'origin': order.name,
    #                     'move_ids': [(0, 0, {
    #                         'product_id': line.product_id.id,
    #                         'name': line.name,
    #                         'product_uom_qty': line.product_qty,
    #                         'product_uom': line.product_uom.id,
    #                         'date': line.date_planned,
    #                         'location_id': order.partner_id.property_stock_supplier.id,
    #                         'location_dest_id': self._get_destination_location(),
    #                         'purchase_line_id': line.id,
    #                     })]
    #                 }
    #                 # Create a normal picking for lines without delivery schedules
    #                 self.env['stock.picking'].create(picking_vals)
    #
    #     return res

    #custom the _create_picking based on delivery schedule for brac odoo purchase order if the order has delivery schedule then create picking based on the schedule
    def _create_picking(self):
        StockPicking = self.env['stock.picking']

        # Iterate over each purchase order
        for order in self:
            # Check for order state 'purchase' or 'done'
            if order.state not in ('purchase', 'done'):
                continue

            # If the order contains products that are either storable or consumable
            if not any(product.type in ['product', 'consu'] for product in order.order_line.product_id):
                continue

            # Ensure that the correct company is set
            order = order.with_company(order.company_id)

            # Find existing pickings that are not done or cancelled
            pickings = order.picking_ids.filtered(lambda x: x.state not in ('done', 'cancel'))

            # If there are no existing pickings, create a new one
            if not pickings:
                res = order._prepare_picking()
                picking = StockPicking.with_user(SUPERUSER_ID).create(res)
                pickings = picking
            else:
                picking = pickings[0]

            # Initialize an empty list to collect stock moves
            all_moves = self.env['stock.move']

            # Iterate over each order line
            for line in order.order_line:
                if line.delivery_schedule_ids:
                    # If the order line has delivery schedules, create pickings based on those schedules
                    for schedule in line.delivery_schedule_ids:
                        picking_vals = {
                            'partner_id': order.partner_id.id,
                            'picking_type_id': order.picking_type_id.id,
                            'location_dest_id': schedule.delivery_place.lot_stock_id.id,
                            'location_id': order.partner_id.property_stock_supplier.id,
                            'scheduled_date': schedule.date,
                            'origin': order.name,
                            'move_ids': [(0, 0, {
                                'product_id': line.product_id.id,
                                'name': line.name,
                                'product_uom_qty': schedule.quantity,
                                'product_uom': line.product_uom.id,
                                'date': schedule.date,
                                'location_id': order.partner_id.property_stock_supplier.id,
                                'location_dest_id': schedule.delivery_place.lot_stock_id.id,
                                'purchase_line_id': line.id,
                            })]
                        }
                        # Create a picking for each delivery schedule
                        StockPicking.create(picking_vals)
                else:
                    # If no delivery schedules exist, create a regular stock move for the order line
                    moves = order.order_line._create_stock_moves(picking)
                    moves = moves.filtered(lambda x: x.state not in ('done', 'cancel'))._action_confirm()
                    all_moves |= moves  # Add these moves to the all_moves list

                    # Assign sequence numbers to stock moves
                    seq = 0
                    for move in sorted(moves, key=lambda move: move.date):
                        seq += 5
                        move.sequence = seq

                    # Assign moves to pickings
                    moves._action_assign()

            # Only call _get_impacted_pickings and confirm forward pickings if moves were created
            if all_moves:
                # Get forward pickings (created by push rules) and confirm them
                forward_pickings = self.env['stock.picking']._get_impacted_pickings(all_moves)
                (pickings | forward_pickings).action_confirm()

                # Log the creation of the picking
                picking.message_post_with_source(
                    'mail.message_origin_link',
                    render_values={'self': picking, 'origin': order},
                    subtype_xmlid='mail.mt_note',
                )

        return True


    def action_copy_from_rfq(self):
        """
        This method will copy delivery schedules from the associated RFQ (Request for Quotation)
        to the Purchase Order's delivery schedule.
        """
        if not self.rfq_id:
            raise ValidationError(_('Please link at least one RFQ to this Purchase Order.'))

        # Clear existing delivery schedules if needed
        self.delivery_schedule_ids.unlink()

        # Loop through the linked RFQ
        for rfq in self.rfq_id:
            # Find corresponding RFQ Delivery Schedule records
            rfq_schedules = self.env['request.for.quotation.delivery.schedule'].search([
                ('rfq_id', '=', rfq.id)
            ])

            # Loop through each RFQ schedule and map to the corresponding purchase order line
            for rfq_schedule in rfq_schedules:
                # Find the matching purchase order line based on the product
                matching_order_line = self.order_line.filtered(lambda line: line.product_id == rfq_schedule.product_id)

                if not matching_order_line:
                    raise ValidationError(
                        _('No matching purchase order line found for product: %s' % rfq_schedule.product_id.name))

                # Create corresponding Purchase Delivery Schedule records
                self.env['purchase.delivery.schedule'].create({
                    'purchase_id': self.id,
                    'product_id': rfq_schedule.product_id.id,
                    'assign_person': rfq_schedule.assign_person.id,
                    'date': rfq_schedule.accepted_date,
                    'quantity': rfq_schedule.delivery_qty,
                    'delivery_place': rfq_schedule.delivery_place.id,
                    'order_line_id': matching_order_line.id,  # Assign the correct purchase order line
                })

        return True


class PurchaseOrderLine(models.Model):
    _inherit = 'purchase.order.line'

    req_ids = fields.Many2one(
        'brac.purchase.requisition', string='Requisition',
        default=lambda self: self.env.context.get('requisition_ids')
    )

    requisition_line_ids = fields.Many2one('brac.purchase.requisition.line', string='Requisition Lines')
    specification = fields.Text(string='Specification')
    rfq_line_ids = fields.Binary(compute='compute_rfq_lines')

    # storing the domain data in this filed
    product_domain_ids = fields.Many2many('product.product', compute='_compute_product_domain')
    lot_id = fields.Many2one(
        'request.for.quotation.line',
        string='RFQ LOT', domain="""[('id', 'in', rfq_line_ids)]"""
    )
    requisition_id = fields.Many2one(
        comodel_name='brac.purchase.requisition',
        string='Purchase Requisition',
    )
    requisition_line_id = fields.Many2one(
        comodel_name='brac.purchase.requisition.line',
        string='Requisition Lines'
    )

    delivery_schedule_ids = fields.One2many('purchase.delivery.schedule', 'order_line_id', string="Delivery Schedules")

    def _compute_display_name(self):
        for rec in self:
            if rec.lot_id and rec.lot_id.lot_number:
                rec.display_name = f"{rec.lot_id.lot_number} - {rec.lot_id.lot_number}"
            else:
                rec.display_name = rec.product_id.display_name  # Fallback if lot_id or lot_number is missing
            # rec.display_name = f"{rec.lot_number} - {rec.lot_id.lot_number}"

    @api.depends('order_id.rfq_id')
    def compute_rfq_lines(self):
        for rec in self:
            rec.rfq_line_ids = list(
                set(rec.order_id.rfq_id.line_ids.mapped('id')) -
                set(rec.order_id.order_line.filtered(lambda line: line.id != rec.id).mapped('lot_id.id'))
            )

    # @api.onchange('lot_id')
    # def onchange_lot_id(self):
    #     for line in self:
    #         line.product_id = line.lot_id.product_id.id
    #         line.product_qty = line.lot_id.product_uom_qty
    #         line.product_uom = line.lot_id.uom_id.id
    #         line.price_unit = line.lot_id.price_unit
    #         line.price_subtotal = line.lot_id.subtotal
    #         line.specification = line.lot_id.specification
    #         line.requisition_id = line.lot_id.requisition_id.id
    #         line.requisition_line_id = line.lot_id.requisition_line_id.id

    # preparing dynamic domain in odoo17 based on req_id (this function is for preparing domain but not used right now)

    @api.onchange('lot_id')
    def onchange_lot_id(self):
        """
        Onchange method to update fields based on selected Lot/Serial.
        """
        for line in self:
            if line.lot_id:
                line.product_id = line.lot_id.product_id.id
                line.product_qty = line.lot_id.product_uom_qty
                line.product_uom = line.lot_id.uom_id.id
                line.price_unit = line.lot_id.price_unit
                line.price_subtotal = line.lot_id.subtotal
                line.specification = line.lot_id.specification
                line.requisition_id = line.lot_id.requisition_id.id
                line.requisition_line_id = line.lot_id.requisition_line_id.id

    @api.onchange('product_id')
    def _onchange_product_id(self):
        """
        Override default product_id onchange to respect lot_id if selected.
        If lot_id exists, do not execute default product_id logic, else proceed with default.
        """
        # Check if lot_id is present; if so, bypass default behavior
        if self.lot_id:
            self.onchange_lot_id()  # Skip the default onchange for product_id if lot_id is set

        # If lot_id is not set, proceed with default onchange behavior
        return super(PurchaseOrderLine, self)._onchange_product_id()



    @api.onchange('req_ids')
    def _compute_product_domain(self):
        if self.req_ids:
            # Gather all product_ids from the requisition lines
            product_ids = self.req_ids.mapped('line_ids.product_id').ids
            self.product_domain_ids = [(6, 0, product_ids)]
        else:

            # No requisition IDs means no products should be available
            # self.product_domain_ids = [(6, 0, [])]

            # No requisition IDs means show all products
            self.product_domain_ids = [(6, 0, self.env['product.product'].search([]).ids)]

    @api.onchange('product_id')
    def _onchange_product_id(self):
        if self.product_id and self.req_ids:
            # Fetch requisition lines for the selected product
            req_line = self.req_ids.line_ids.filtered(lambda l: l.product_id == self.product_id)
            if req_line:
                # Update specification and product_qty based on requisition line
                self.specification = req_line[0].specification or ''  # Replace with your field
                self.product_qty = req_line[0].product_uom_qty
                self.price_unit = req_line[0].price_unit
            else:
                # Clear fields if no matching requisition line is found
                self.specification = ''
                self.product_qty = 0.0
        else:
            # Clear fields if no product or req_ids
            self.specification = ''
            self.product_qty = 0.0

    def write(self, vals):
        for line in self:
            # Check if the price unit is being changed
            if 'price_unit' in vals and line.price_unit != vals['price_unit']:
                # Create a record in the price history table
                self.env['purchase.order.line.price.history'].create({
                    'po_id': line.order_id.id,  # Linking to purchase order
                    'purchase_order_line_id': line.id,
                    'product_id': line.product_id.id,
                    'old_price': line.price_unit,
                    'new_price': vals['price_unit'],
                    'change_date': fields.Datetime.now(),
                    'user_id': self.env.user.id,
                })

        # Call the super method to continue the write process
        return super(PurchaseOrderLine, self).write(vals)

    def delivery_schedule_wizard(self):
        return {
            'type': 'ir.actions.act_window',
            'name': _('Delivery Schedule'),
            'res_model': 'purchase.delivery.schedule.wizard',
            'target': 'new',
            'view_mode': 'form',
            'view_type': 'form',
            'context': {
                # 'default_order_id':self.purchase_id,
                'default_order_line': self.id,
                'default_purchase_id': self.order_id.id,
                'default_product_id': self.product_id.id,  # Adjust if needed
                # 'default_uom_id': self.uom_id.id,
                'default_quantity': self.product_qty,  # Adjust if needed
            },
        }


class PurchaseOrderApproval(models.Model):
    _name = 'po.approval.history'
    _rec_name = 'po_id'
    _description = 'Approval History'

    date = fields.Datetime('Date', default=fields.Datetime.now)
    stage_id = fields.Many2one('approval.line', string='Approval Stage')
    user_id = fields.Many2one('res.users', 'Action Taken By', default=lambda self: self.env.user)
    action_type = fields.Selection(
        [
            ('authorized', 'Authorized'),
            ('sent_back', 'Sent Back'),
            ('review', 'Review')
        ],
        required=True
    )
    po_id = fields.Many2one(
        comodel_name='purchase.order',
        string="Purchase Order",
        required=True,
        ondelete='cascade',
        index=True,
        copy=False)
    note = fields.Text('Note', translate=True)


class ApprovalLine(models.Model):
    _inherit = 'approval.config'

    approval_type = fields.Selection(selection_add=[('po', 'PO')], ondelete={'po': 'set default'})


class PurchaseOrderLinePriceHistory(models.Model):
    _name = 'purchase.order.line.price.history'
    _rec_name = 'po_id'
    _description = 'Purchase Order Line Price History'

    po_id = fields.Many2one('purchase.order', string='Purchase Order', required=True)
    purchase_order_line_id = fields.Many2one('purchase.order.line', string='Purchase Order Line', required=True)
    product_id = fields.Many2one('product.product', string='Product', required=True)
    old_price = fields.Float(string='Old Price', required=True)
    new_price = fields.Float(string='New Price', required=True)
    change_date = fields.Datetime(string='Change Date', default=fields.Datetime.now)
    user_id = fields.Many2one('res.users', string='Changed By', default=lambda self: self.env.user)


class PurchaseDeliverySchedule(models.Model):
    _name = 'purchase.delivery.schedule'
    _description = 'Delivery Schedule for Purchase Order Line'

    purchase_id = fields.Many2one(
        comodel_name='purchase.order',
        string="Purchase Order",
        required=False,
        ondelete='cascade',
        index=True,
        copy=False
    )
    product_id = fields.Many2one('product.product', string='Product', ondelete='restrict')
    assign_person = fields.Many2one('hr.employee', string='Assigned Person', required=True, ondelete='restrict')
    date = fields.Date('Scheduled Delivery Date', required=True)
    quantity = fields.Float('Scheduled Quantity', required=True)
    order_line_id = fields.Many2one('purchase.order.line', string="Purchase Order Line", required=True)
    delivery_place = fields.Many2one('stock.warehouse', string='Delivery Location', auto_join=True)

    @api.constrains('product_id', 'quantity')
    def _check_product_and_qty(self):
        for schedule in self:
            order_line = self.env['purchase.order.line'].search([
                ('order_id', '=', schedule.purchase_id.id),
                ('product_id', '=', schedule.product_id.id)
            ], limit=1)
            if not order_line:
                raise ValidationError(_('The product %s is not listed in the RFQ lines.') % schedule.product_id.name)
            if schedule.quantity > order_line.product_qty:
                raise ValidationError(_(
                    'The delivery quantity (%s) for product %s exceeds the available quantity (%s) in the RFQ line.'
                ) % (schedule.quantity, schedule.product_id.name, order_line.product_qty))

    @api.depends('product_id')
    def _compute_uom_id(self):
        for line in self:
            if line.product_id:
                line.uom_id = line.product_id.uom_id.id
            else:
                line.uom_id = False
