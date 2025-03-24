# -*- coding: utf-8 -*-
# from importlib.metadata import distribution
#
# from openpyxl.styles.builtins import total

from odoo import models, fields, api, _
from odoo.exceptions import UserError

import logging

from odoo.exceptions import ValidationError

_logger = logging.getLogger(__name__)


class InheritProductVarient(models.Model):
    _inherit = 'product.product'
    _description = 'Product Variant in Sales Requisition'

    credit_price = fields.Float(string='Credit Sales Price')


class SalesRequisitionLine(models.Model):
    _name = 'sales.requisition.line'
    _description = 'Sales Requisition Line'
    _sql_constraints = [
        ('unique_semen_requisition', 'unique(requisition_id, product_id)',
         'A semen can only be in requisition for once at a time!'),
        ('unique_material_requisition', 'unique(requisition_id, product_variant_id)',
         'A material can only be in requisition for once at a time!'),
    ]
    requisition_id = fields.Many2one('sales.requisition', string="Requisition", required=True, ondelete='cascade')
    product_id = fields.Many2one('product.template', string="Product", required=False)
    product_variant_id = fields.Many2one('product.product', string="Product", required=False)
    product_specification = fields.Char(string="Product Specification",
                                        related="product_variant_id.product_specification")
    # product_uom_qty = fields.Float(string="Quantity", required=True)
    product_qty = fields.Float('Demand Quantity', digits=(16, 0), default=1.0, store=True,
                               readonly=False,
                               required=True)
    product_uom_id = fields.Many2one('uom.uom', 'UoM', store=True, readonly=False)
    product_domain = fields.Binary('Product Domain', compute='_compute_product_domain')
    price_unit = fields.Float(string="Unit Price", digits='Product Price', store=True, readonly=True)
    price_subtotal = fields.Float(string="Subtotal", compute='_compute_subtotal')
    distribution_qty = fields.Float('Distributed Quantity', digits=(16, 0), compute='_compute_distribution_qty',
                                    store=False, compute_sudo=True)
    received_qty = fields.Float('Received Quantity', digits=(16, 0), compute='compute_received_quantity',
                                compute_sudo=True)
    remaining_qty = fields.Float('Distribution Remaining Quantity', digits=(16, 0), compute='_compute_remaining_qty',
                                 compute_sudo=True)
    stock_move_ids = fields.One2many('stock.move', 'requisition_line_id')
    stock_move_line_ids = fields.One2many('stock.move.line', 'requisition_line_id')
    today_stock = fields.Float(string="Current Stock", digits=(16, 0), readonly=True, store=True)
    transfer_distribution_line_ids = fields.One2many('transfer.distribution.line', 'semen_requisition_line_id')
    sale_order_line_ids = fields.One2many('sale.order.line', 'requisition_line_id')
    ordered_qty = fields.Float(string="Ordered Quantity", compute='_compute_ordered_qty', store=False,
                               compute_sudo=True)
    remaining_ordered_qty = fields.Float(string="Remaining Quantity", compute='_compute_ordered_qty', compute_sudo=True)

    @api.depends('sale_order_line_ids.product_uom_qty', 'sale_order_line_ids.order_id.state')
    def _compute_ordered_qty(self):
        for record in self:
            record.ordered_qty = sum(
                sl.product_uom_qty for sl in record.sale_order_line_ids if sl.order_id.state not in ('cancel', 'draft'))
            record.remaining_ordered_qty = max(record.product_qty - record.ordered_qty, 0.0)
            if record.remaining_ordered_qty != 0.0:
                record.requisition_id.is_fully_ordered = False

    @api.depends('transfer_distribution_line_ids.demand_quantity', 'transfer_distribution_line_ids.transfer_id.state')
    def _compute_distribution_qty(self):
        for rec in self:
            distribution_lines = rec.transfer_distribution_line_ids.filtered(
                lambda line: line.transfer_id.state == 'confirm')
            rec.distribution_qty = sum(line.demand_quantity for line in distribution_lines)

    @api.depends('requisition_id.type', 'requisition_id.sales_requisition_type')
    def _compute_product_domain(self):
        for rec in self:
            if rec.requisition_id.type == 'semen_requisition':
                rec.product_domain = [('can_semen_req', '=', True)]
            elif rec.requisition_id.type == 'material_saleable':
                rec.product_domain = [('can_material_saleable_req', '=', True)]
            else:
                if rec.requisition_id.sales_requisition_type == 'asc':
                    rec.product_domain = [('can_material_non_saleable_req', '=', True)]
                else:
                    rec.product_domain = [('can_material_lab_saleable_req', '=', True)]
            # if rec.requisition_id.type == 'semen_requisition':
            #     rec.product_domain = [('is_eligible_jss', '=', True), ('is_animal_product', '=', False),
            #                           ('is_vehicle_cost', '=', False), ('is_driver_cost', '=', False),
            #                           ('is_insurance', '=', False), ('is_ln2_product', '=', False),
            #                           ('is_semen_container', '=', False)]
            # elif rec.requisition_id.type == 'material_non_saleable':
            #     rec.product_domain = [('sale_ok', '=', False), ('is_animal_product', '=', False),
            #                           ('is_vehicle_cost', '=', False), ('is_insurance', '=', False),
            #                           ('is_driver_cost', '=', False), ('is_eligible_jss', '=', False),
            #                           ('is_ln2_product', '=', False), ('detailed_type', '!=', 'service')]
            # else:
            #     rec.product_domain = [('sale_ok', '=', True), ('is_animal_product', '=', False),
            #                           ('is_vehicle_cost', '=', False), ('is_insurance', '=', False),
            #                           ('is_vehicle_cost', '=', False), ('is_eligible_jss', '=', False),
            #                           ('is_ln2_product', '=', False), ('detailed_type', '!=', 'service')]

    @api.onchange('product_id', 'product_variant_id', 'requisition_id.asc_id')
    def _compute_today_stock(self):
        for line in self:
            # Ensure we have a product and an ASC linked to a warehouse
            if line.product_id and line.requisition_id.asc_id:
                # Get the ASC's warehouse, assuming you have a field in ASC model linking to a warehouse
                warehouse = line.requisition_id.asc_id.warehouse_id  # Replace 'warehouse_id' if field name differs

                # If the ASC has a warehouse associated
                if warehouse:
                    stock = line.product_id.with_context(
                        {'warehouse': warehouse.id}, ).qty_available
                    # Get today's stock quantity from stock.quant based on warehouse and produc
                    line.today_stock = stock if stock else 0.0
                else:
                    line.today_stock = 0.0

            elif line.product_variant_id and line.requisition_id.asc_id:
                warehouse = line.requisition_id.asc_id.warehouse_id  # Replace 'warehouse_id' if field name differs

                # If the ASC has a warehouse associated
                if warehouse:
                    stock = line.product_variant_id.with_context(
                        {'warehouse': warehouse.id}, ).qty_available
                    # Get today's stock quantity from stock.quant based on warehouse and produc
                    line.today_stock = stock if stock else 0.0
                else:
                    line.today_stock = 0.0
            # No warehouse associated
            else:
                line.today_stock = 0.0  # No product or ASC associated

    # @api.depends('stock_move_ids', 'stock_move_line_ids')
    # def compute_received_quantity(self):
    #     for rec in self:
    #         if rec.requisition_id.type == 'semen_requisition':
    #             rec.received_qty = sum(sm.quantity for sm in rec.stock_move_line_ids if sm.state == 'done')
    #         else:
    #             rec.received_qty = sum(sm.quantity for sm in rec.stock_move_ids if sm.state == 'done')

    def compute_received_quantity(self):
        for line in self:
            qty = 0.0
            outgoing_moves, incoming_moves = line._get_outgoing_incoming_moves()
            for move in outgoing_moves:
                qty -= move.product_uom._compute_quantity(move.quantity, line.product_uom_id,
                                                          rounding_method='HALF-UP')
            for move in incoming_moves:
                qty += move.product_uom._compute_quantity(move.quantity, line.product_uom_id,
                                                          rounding_method='HALF-UP')
            line.received_qty = qty

    def _get_outgoing_incoming_moves(self):

        outgoing_moves = self.env['stock.move']
        incoming_moves = self.env['stock.move']
        picking_ids = self.env['stock.picking'].search(
            [('sales_requisition_id', '=', self.requisition_id.id), ('state', '=', 'done')])

        if self.requisition_id.type == 'semen_requisition':

            moves = picking_ids.move_ids.filtered(
                lambda
                    r: r.state == 'done' and not r.scrapped and self.product_id == r.product_id.product_tmpl_id)

        else:
            moves = picking_ids.move_ids.filtered(
                lambda
                    r: r.state == 'done' and not r.scrapped and self.product_variant_id == r.product_id)

        if self.requisition_id.type in (
                'semen_requisition', 'material_saleable') or self.requisition_id.sales_requisition_type == 'asc':
            for move in moves:
                if move.location_dest_id.warehouse_id.id == self.requisition_id.asc_id.warehouse_id.id:
                    incoming_moves |= move
                elif move.location_id.warehouse_id.id == self.requisition_id.asc_id.warehouse_id.id:
                    outgoing_moves |= move

        else:
            for move in moves:
                if move.location_dest_id.warehouse_id.id == self.requisition_id.bull_station_id.warehouse_id.id:
                    incoming_moves |= move
                elif move.location_id.warehouse_id.id == self.requisition_id.bull_station_id.warehouse_id.id:
                    outgoing_moves |= move

        return outgoing_moves, incoming_moves

    @api.depends('product_qty', 'distribution_qty', 'received_qty')
    def _compute_remaining_qty(self):
        for line in self:
            if line.requisition_id.type == 'semen_requisition':
                line.remaining_qty = line.product_qty - line.distribution_qty
            else:
                line.remaining_qty = line.product_qty - line.received_qty

    # product_domain_ids = fields.Many2many('product.product', compute='_compute_product_domain_ids')

    # @api.depends('requisition_id.type')
    # def _compute_product_domain_ids(self):
    #     for rec in self:
    #         if rec.requisition_id.type == 'semen_requisition':
    #             rec.product_domain_ids = self.env['product.product'].sudo().search([('is_eligible_jss', '=', True)])
    #         else:
    #             rec.product_domain_ids = self.env['product.product'].sudo().search([])

    @api.onchange('product_id')
    def onchange_product_id(self):
        for rec in self:
            if rec.product_id:
                rec.product_specification = rec.product_id.product_specification
            else:
                rec.product_specification = ''

    @api.constrains('product_qty')
    def constraint_product(self):
        for rec in self:
            if rec.product_qty <= 0:
                raise UserError('Product quantity must be greater than 0')

    @api.depends('product_qty', 'product_variant_id', 'product_id', 'requisition_id.type',
                 'requisition_id.payment_type')
    def _compute_subtotal(self):
        for rec in self:
            if rec.requisition_id.type == 'semen_requisition':
                rec.price_unit = rec.product_id.list_price
            else:
                if rec.requisition_id.payment_type == 'credit':
                    if rec.product_variant_id.credit_price:
                        rec.price_unit = rec.product_variant_id.credit_price
                    else:
                        rec.price_unit = rec.product_variant_id.lst_price
                else:
                    rec.price_unit = rec.product_variant_id.lst_price

            rec.price_subtotal = rec.product_qty * rec.price_unit

    @api.onchange('product_id', 'product_variant_id')
    def onchange_product_id(self):
        for rec in self:
            if rec.product_variant_id:
                rec.product_uom_id = rec.product_variant_id.uom_id.id
            else:
                rec.product_uom_id = rec.product_id.uom_id.id


class SalesRequisition(models.Model):
    _name = 'sales.requisition'
    _inherit = ['mail.thread', 'mail.activity.mixin', 'image.mixin']
    _description = 'Sales Requisition'
    _order = 'final_approval_time desc'

    # def _get_default_type(self):
    #     self.env.registry.clear_cache()
    #     # Retrieve the default type from the context, or use 'material_saleable' as a fallback
    #     return self.env.context.get('default_type')

    requisition_number = fields.Char(string="Requisition Number", readonly=True, default='New', required=True,
                                     copy=False)
    name = fields.Char(string="Requisition Name", readonly=True, default='New', required=True,
                       copy=False)
    requested_by = fields.Many2one('res.users', string='Requested By', default=lambda self: self.env.user, )
    asc_id = fields.Many2one('misl.area.sales.center', string="Area Sales Center(ASC)", ondelete='restrict',
                             tracking=True)
    asc_code = fields.Char('ASC Code', related='asc_id.code')
    aisp_id = fields.Many2one('res.partner', string="AISP", ondelete='restrict', domain="""[('asc_id', '=', asc_id)]""",
                              tracking=True)
    aisp_brac_id = fields.Char(string="AISP ID", related='aisp_id.aisp_id')
    zone_id = fields.Many2one('misl.zone', string="Zone", related='asc_id.zone_id', readonly=True, store=True)
    roadmap_id = fields.Many2one('misl.roadmap', string='Roadmap', related='asc_id.roadmap_id', store=True)
    region_id = fields.Many2one('misl.region', string="Region", related='asc_id.region_id', store=True, readonly=True)
    requisition_date = fields.Date(string="Requisition Date", default=fields.Date.today(), required=True, tracking=True)
    received_amount = fields.Float(string="Received Amount", tracking=True)
    remaining_amount = fields.Float(string="Remaining Amount", compute='compute_remaining_amount', compute_sudo=True)
    bull_station_id = fields.Many2one('bull.station', string='Bull Station')
    total_semen = fields.Integer(string="Total Semen", compute='_compute_total_semen', store=True, readonly=True)
    total_amount = fields.Float(string="Total Amount", compute='_compute_total_amount', store=True, readonly=True)

    type = fields.Selection([('semen_requisition', 'Semen Requisition'),
                             ('material_saleable', 'Material Saleable'),
                             ('material_non_saleable', 'Material Non Saleable')],
                            string="Type", required=True, readonly=False)

    sales_requisition_type = fields.Selection([('asc', 'ASC'), ('lab', 'LAB')], string='Requisition From',
                                              tracking=True)

    payment_type = fields.Selection([('cash', 'Cash'), ('credit', 'Credit'), ('none', 'None')], string="Payment Type",
                                    required=True,
                                    default='cash')
    state = fields.Selection([('draft', 'Draft'), ('approval_pending', 'Approval Pending'), ('approved', 'Approved'),
                              ('canceled', 'Canceled')], string='Approval Status', readonly=True, default='draft',
                             tracking=True, copy=False)

    approval_stage_id = fields.Many2one(
        'approval.line',
        string="Approval Stage",
        readonly=False, copy=False,
        domain="[('config_id.approval_type', '=', type), ('config_id.material_non_salable_subtype', '=', sales_requisition_type)]",
        help="Current approval stage."
    )

    is_approved = fields.Boolean(string="Is Approved", readonly=True, default=False,
                                 help="Indicates if the approval process is fully approved.")
    final_approval_time = fields.Datetime(string="Final Approval Time", readonly=True)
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
    ], string="For the Month", required=True, default=str(fields.Date.today().month))
    distribution_id = fields.Many2one('transfer.distribution', string="Distribute", readonly=True)
    company_id = fields.Many2one('res.company', string='Company', default=lambda self: self.env.company)
    picking_id = fields.Many2one('stock.picking', string="Picking", readonly=True)
    transfer_status = fields.Selection([('pending', 'Pending'), ('partial', 'Partially Received'),
                                        ('full', 'Fully Received')], string='Receiving Status',
                                       compute='_compute_transfer_status', default='pending', compute_sudo=True)
    picking_count = fields.Integer(string="Pickings", compute='_compute_picking_count', compute_sudo=True)
    distribution_count = fields.Integer(string="Pickings", compute='_compute_distribution_count', compute_sudo=True)
    processing_status = fields.Selection([('pending', 'Pending'), ('partial', 'Partially Transferred'),
                                          ('full', 'Fully Transferred')], string='Transfer Status',
                                         compute='_compute_processing_status', default='pending', store=False,
                                         compute_sudo=True)

    is_fully_ordered = fields.Boolean(string="Is Fully Ordered", compute='_compute_is_fully_ordered', store=True)
    distribution_status = fields.Selection(
        [('pending', 'Pending'), ('partial', 'Partially Distributed'), ('full', 'Fully Distributed')],
        string='Distribution Status', compute='_compute_distribution_status',
        default='pending', compute_sudo=True)
    transfer_distribution_count = fields.Integer(string="Distribution Count", compute="_compute_transfer_distribution",
                                                 compute_sudo=True)

    qa_status = fields.Selection([('pending', "Pending"), ('partial', "Partial"),
                                  ('done', "Done"), ], compute='_compute_qa_status', compute_sudo=True)

    has_cancel_permission = fields.Boolean(string='Has Cancel Permission',
                                           default=lambda self: self.env.user.has_group('base.group_erp_manager'),
                                           compute='_compute_has_edit_permission')
    destination_location_id = fields.Many2one('stock.location', string='Destination Location')
    bull_station_warehouse_id = fields.Many2one('stock.warehouse', related='bull_station_id.warehouse_id', string='Bull Station Warehouse')

    def _compute_has_edit_permission(self):
        for rec in self:
            if rec.env.user.has_group('base.group_erp_manager'):
                rec.has_cancel_permission = True
            else:
                if rec.state in ('approved', 'canceled'):
                    rec.has_cancel_permission = False
                else:
                    rec.has_cancel_permission = True

    def _compute_qa_status(self):
        for rec in self:
            if rec.type == 'semen_requisition':
                if all(dist.qc_status == 'pending' for dist in
                       rec.requisition_line_ids.transfer_distribution_line_ids.transfer_id):
                    rec.qa_status = 'pending'

                elif all(dist.qc_status == 'qc_passed' for dist in
                         rec.requisition_line_ids.transfer_distribution_line_ids.transfer_id):
                    if sum(rec.requisition_line_ids.transfer_distribution_line_ids.mapped(
                            'transfer_quantity')) == rec.total_semen:
                        rec.qa_status = 'done'
                    else:
                        rec.qa_status = 'partial'

                elif any(dist.qc_status == 'qc_passed' for dist in
                         rec.requisition_line_ids.transfer_distribution_line_ids.transfer_id):
                    rec.qa_status = 'partial'

                else:
                    rec.qa_status = 'pending'

            else:
                rec.qa_status = 'pending'

    @api.depends('requisition_line_ids.transfer_distribution_line_ids')
    def _compute_transfer_distribution(self):
        for requisition in self:
            all_transfer_lines = requisition.requisition_line_ids.mapped('transfer_distribution_line_ids')
            requisition.transfer_distribution_count = len(all_transfer_lines.mapped('transfer_id'))

    def action_view_transfer_distribution(self):
        self.ensure_one()
        transfer_ids = self.requisition_line_ids.mapped('transfer_distribution_line_ids.transfer_id')

        action = {
            'name': _('Transfer Distributions'),
            'type': 'ir.actions.act_window',
            'res_model': 'transfer.distribution',
            'view_mode': 'tree,form',
            'domain': [('id', 'in', transfer_ids.ids)],
            'context': dict(create=False),
        }
        return action

    @api.depends('requisition_line_ids.distribution_qty', 'requisition_line_ids.product_qty')
    def _compute_distribution_status(self):
        for rec in self:
            total_distributed = sum(line.distribution_qty for line in rec.requisition_line_ids)
            total_demand = sum(line.product_qty for line in rec.requisition_line_ids)
            if total_distributed == total_demand:
                rec.distribution_status = 'full'
            elif total_distributed == 0:
                rec.distribution_status = 'pending'
            else:
                rec.distribution_status = 'partial'

    @api.depends('requisition_line_ids', 'requisition_line_ids.remaining_ordered_qty',
                 'requisition_line_ids.ordered_qty', 'requisition_line_ids.sale_order_line_ids',
                 'requisition_line_ids.product_qty', 'approval_stage_id', )
    def _compute_is_fully_ordered(self):
        for rec in self:
            rec.is_fully_ordered = True
            for line in rec.requisition_line_ids:
                if line.product_qty != line.ordered_qty:
                    rec.is_fully_ordered = False

    @api.depends('requisition_line_ids.product_qty', 'requisition_line_ids.received_qty')
    def _compute_transfer_status(self):
        for rec in self:
            if all(line.received_qty >= line.product_qty for line in rec.requisition_line_ids):
                rec.transfer_status = 'full'
            elif any(line.received_qty > 0 for line in rec.requisition_line_ids):
                rec.transfer_status = 'partial'
            else:
                rec.transfer_status = 'pending'

    @api.depends('requisition_line_ids.transfer_distribution_line_ids.transfer_quantity',
                 'requisition_line_ids.product_qty')
    def _compute_processing_status(self):
        """Might be incomplete"""
        for rec in self:
            if rec.type == 'semen_requisition':
                total_transferred = 0.0
                total_demand = 0.0

                for line in rec.requisition_line_ids:
                    total_transferred += sum(line.transfer_distribution_line_ids.mapped('transfer_quantity'))
                    total_demand += line.product_qty

                    if total_transferred == total_demand:
                        rec.processing_status = 'full'
                    elif total_transferred == 0.0:
                        rec.processing_status = 'pending'
                    else:
                        rec.processing_status = 'partial'
            else:
                pickings = self.env['stock.picking'].sudo().search(
                    [('sales_requisition_id', '=', rec.id)] if rec.id else [])
                if pickings:
                    if all(picking.state in ['done', 'src_confirm', 'dst_confirm'] for picking in pickings):
                        rec.processing_status = 'full'
                    elif any(picking.state in ['done', 'src_confirm', 'dst_confirm'] for picking in pickings):
                        rec.processing_status = 'partial'
                    else:
                        rec.processing_status = 'pending'
                else:
                    rec.processing_status = 'pending'

    @api.model
    def default_get(self, fields):
        res = super().default_get(fields)
        domain = []
        if 'type' in res:
            domain.append(('config_id.approval_type', '=', res['type']))
            if res['type'] == 'material_non_saleable' and 'sales_requisition_type' in res:
                domain.append(('config_id.material_non_salable_subtype', '=', res['sales_requisition_type']))
            res['approval_stage_id'] = self.env['approval.line'].search(domain, order='sequence', limit=1).id
        return res

    def button_cancel(self):
        for rec in self:
            rec.state = 'canceled'

    @api.depends('picking_id')
    def _compute_picking_count(self):
        for requisition in self:
            requisition.picking_count = self.env['stock.picking'].search_count(
                [('sales_requisition_id', '=', requisition.id)])

    @api.depends('distribution_id')
    def _compute_distribution_count(self):
        for distribution in self:
            distribution.distribution_count = self.env['transfer.distribution'].search_count(
                [('requisition_id', '=', distribution.id)])

    def action_view_picking(self):
        self.ensure_one()
        action = {
            'name': _('Stock Picking'),
            'type': 'ir.actions.act_window',
            'res_model': 'stock.picking',
            'view_mode': 'tree,form',
            'domain': [('sales_requisition_id', '=', self.id)],
            'context': dict(create=False),
        }
        return action

    def action_view_distribution(self):
        self.ensure_one()
        action = {
            'name': _('Transfer Distribution'),
            'type': 'ir.actions.act_window',
            'res_model': 'transfer.distribution',
            'view_mode': 'tree,form',
            'domain': [('requisition_id', '=', self.id)],
            'context': dict(create=False),
        }
        return action

    @api.onchange('aisp_id')
    def _set_asc_id(self):
        if self.aisp_id:
            self.asc_id = self.aisp_id.asc_id.id

    @api.depends('requisition_line_ids.price_subtotal')
    def _compute_total_amount(self):
        for rec in self:
            rec.total_amount = sum(line.price_subtotal for line in rec.requisition_line_ids)

        # for record in self:
        #     record.total_amount = sum(
        #         line.product_id.lst_price * line.product_qty for line in record.requisition_line_ids)

    @api.depends('requisition_line_ids.product_id')
    def _compute_total_semen(self):
        for rec in self:
            product_qtys = [line.product_qty for line in rec.requisition_line_ids if
                            line.product_id.is_eligible_jss]
            rec.total_semen = sum(product_qtys)

    @api.depends('total_amount')
    def compute_remaining_amount(self):
        for rec in self:
            rec.remaining_amount = rec.total_amount

    @api.constrains('requisition_line_ids')
    def _check_requisition_line_ids(self):
        for rec in self:
            if len(rec.requisition_line_ids) < 1:
                raise ValidationError(_('Requisition line is empty.'))

    @api.model
    def create(self, vals):
        if self.env.context.get('default_type') == 'semen_requisition':
            vals['requisition_number'] = self.env['ir.sequence'].next_by_code('sales.requisition.number') or 'New'
            vals['name'] = self.env['ir.sequence'].next_by_code('sales.requisition.name') or 'New'
        elif self.env.context.get('default_type') == 'material_non_saleable':
            vals['requisition_number'] = self.env['ir.sequence'].next_by_code('sales.requisition.number.mns') or 'New'
            vals['name'] = self.env['ir.sequence'].next_by_code('sales.requisition.name.mns') or 'New'
        elif self.env.context.get('default_type') == 'material_saleable':
            vals['requisition_number'] = self.env['ir.sequence'].next_by_code('sales.requisition.number.ms') or 'New'
            vals['name'] = self.env['ir.sequence'].next_by_code('sales.requisition.name.ms') or 'New'
        else:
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
            raise ValidationError("You can't select 'None' payment type with 'Material Saleable' type")

    # @api.depends('total_amount', 'received_amount')
    # def _compute_remaining_quantity(self):
    #     for record in self:
    #         record.remaining_amount = record.total_amount - record.received_amount

    def action_approve_stage(self):
        self.ensure_one()
        self._check_is_valid_payment_type()
        current_stage = self.approval_stage_id
        next_stage = self.env['approval.line'].search([
            ('config_id.approval_type', '=', self.type),
            ('config_id.material_non_salable_subtype', '=', self.sales_requisition_type),
            ('sequence', '>', current_stage.sequence)
        ], order='sequence', limit=1)
        if not self.requisition_line_ids.ids:
            raise ValidationError("You can't Approve an empty requisition line")
        if next_stage and self.env.user in current_stage.user_ids:
            self._log_approval_history(current_stage, next_stage)
            self.approval_stage_id = next_stage.id
            self.state = 'approval_pending'
        elif next_stage and not self.env.user in current_stage.user_ids:
            raise UserError("You are not allowed to approve this stage.")
        elif not next_stage and not self.env.user in current_stage.user_ids:
            raise UserError("You are not allowed to approve this stage.")
        else:
            self._log_approval_history(current_stage, next_stage)
            self.write({
                'is_approved': True,
                'state': 'approved',
                'final_approval_time': fields.Datetime.now()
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
            ('config_id.material_non_salable_subtype', '=', self.sales_requisition_type),
            ('sequence', '<', current_stage.sequence)
        ], order='sequence DESC', limit=1)
        if not previous_stage:
            raise UserError(_("This is the first stage, you cannot send it back further."))
        if previous_stage and self.env.user in current_stage.user_ids:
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

    def action_generate_transfer(self):
        self.ensure_one()
        picking_vals = {}

        if self.state != 'approved':
            raise UserError(_("You can only generate a transfer from an approved requisition!"))

        if self.picking_id:
            raise UserError(_("Transfer has already been generated for this requisition!"))

        if self.distribution_id:
            raise UserError(_("Distribution has already been generated for this requisition!"))

        if self.type == 'semen_requisition':
            distribution_lines = []
            for line in self.requisition_line_ids:
                distribution_lines.append((0, 0, {
                    'name': line.product_id.name,
                    'product_id': line.product_id.id,
                    'demand_quantity': line.product_qty,
                }))

                distribution_vals = {
                    'asc_id': self.asc_id.id,
                    'destination_location': self.asc_id.warehouse_id.lot_stock_id.id,
                    'distribution_line_ids': distribution_lines,
                    'requisition_id': self.id,
                    'type': 'semen_distribution',
                    'request_date': fields.Datetime.now(),
                }

                transfer_distribution = self.env['transfer.distribution'].sudo().create(distribution_vals)
                # Link the generated transfer to the requisition
                self.distribution_id = transfer_distribution.id
                return {
                    'name': _('Transfer Distribution'),
                    'view_type': 'form',
                    'view_mode': 'form',
                    'res_model': 'transfer.distribution',
                    'type': 'ir.actions.act_window',
                    'res_id': transfer_distribution.id,
                }

        if self.type == 'material_non_saleable' and self.sales_requisition_type == 'lab':
            if not self.destination_location_id:
                raise UserError(_("Please select a destination location!"))

            picking_vals = {
                'bull_station_id': self.bull_station_id.id,
                'move_ids_without_package': [(0, 0, {
                    'name': line.product_variant_id.name,
                    'product_id': line.product_variant_id.id,
                    'product_uom_qty': line.product_qty,
                    'quantity': line.product_qty,
                    'location_id': line.requisition_id.bull_station_id.warehouse_id.lot_stock_id.id,
                    'location_dest_id': line.requisition_id.destination_location_id.id,
                    'requisition_line_id': line.id
                }) for line in self.requisition_line_ids],
                'sales_requisition_id': self.id,
                'location_id': self.bull_station_id.warehouse_id.lot_stock_id.id,
                'location_dest_id': self.destination_location_id.id,
                'picking_type_id': self.env['stock.picking.type'].sudo().search(
                    [('code', '=', 'internal'), ('warehouse_id', '=', self.bull_station_id.warehouse_id.id)],
                    limit=1).id,
                'origin': self.name,
                'scheduled_date': fields.Datetime.now(),
            }

        elif self.type == 'material_non_saleable' and self.sales_requisition_type == 'asc' or self.type == 'material_saleable':
            if not self.bull_station_id:
                raise UserError(_("Please select a Bull station to create Transfer!"))
            move_lines = [(0, 0, {
                'name': line.product_variant_id.name,
                'product_id': line.product_variant_id.id,
                'product_uom_qty': line.product_qty,
                'quantity': line.product_qty,
                'location_id': line.requisition_id.bull_station_id.warehouse_id.lot_stock_id.id,
                'location_dest_id': line.requisition_id.asc_id.warehouse_id.lot_stock_id.id,
                'requisition_line_id': line.id,
            }) for line in self.requisition_line_ids]

            picking_vals = {
                'move_ids_without_package': move_lines,
                'location_id': self.bull_station_id.warehouse_id.lot_stock_id.id,
                'location_dest_id': self.asc_id.warehouse_id.lot_stock_id.id,
                'sales_requisition_id': self.id,
                'picking_type_id': self.env['stock.picking.type'].sudo().search(
                    [('code', '=', 'internal'), ('warehouse_id', '=', self.bull_station_id.warehouse_id.id)],
                    limit=1).id,
                'origin': self.name,
                'scheduled_date': fields.Datetime.now(),
            }

        transfer = self.env['stock.picking'].sudo().create(picking_vals)
        self.picking_id = transfer.id

        return {
            'name': _('Stock Picking'),
            'view_type': 'form',
            'view_mode': 'form',
            'res_model': 'stock.picking',
            'type': 'ir.actions.act_window',
            'res_id': transfer.id,
        }

    def generate_da_distribution(self):
        if any(requisition.state != 'approved' for requisition in self):
            raise UserError(_("You can only generate a distribution for approved requisitions!"))

        return {
            'name': _('Distribution Wizard'),
            'type': 'ir.actions.act_window',
            'view_mode': 'form',
            'res_model': 'distribution.wizard',
            'target': 'new',  # Opens in a modal popup
            'context': {
                'default_semen_requisition_ids': [(6, 0, self.ids)],
                'active_ids': self.ids,
            },
        }
