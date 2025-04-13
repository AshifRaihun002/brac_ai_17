# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from odoo.exceptions import UserError, ValidationError

import logging

_logger = logging.getLogger(__name__)

class AreaSalesCenter(models.Model):
    _inherit = 'misl.area.sales.center'

    damage_location_id = fields.Many2one('stock.location', string='Damage Location')


class StockWarehouse(models.Model):
    _inherit = 'stock.warehouse'

    wh_disp_loc_id = fields.Many2one('stock.location', string="Dispatch Location",
                                     help="Location where all the products are placed at")
    wh_da_loc_id = fields.Many2one('stock.location', string="Distribution Agent Location",
                                   help="Location where all the products that are to the distribution agent")
    wh_dmg_loc_id = fields.Many2one('stock.location', string="Damage Location",
                                    help="Location where all the damaged products will be placed")
    qc_location_id = fields.Many2one('stock.location', string='QC Location', help="Location for Quality Control")


class TransferDistributionLine(models.Model):
    _name = 'transfer.distribution.line'
    _description = 'Transfer Distribution Line'

    transfer_id = fields.Many2one('transfer.distribution', string="Distribution Ref", required=True, ondelete='cascade')
    product_id = fields.Many2one('product.product', string="Product", required=True)
    name = fields.Char(string="Name", _related="product_id.name", readonly=True)
    product_uom_qty = fields.Float('UOM Quantity', digits='Product Unit of Measure', default=0.0, store=True,
                                   readonly=False,
                                   required=True)
    demand_quantity = fields.Float(string="Quantity", required=True)
    transfer_quantity = fields.Float(string="Transferred Quantity", compute='_compute_transfer_quantity')
    received_quantity = fields.Float(string="Received Quantity", compute='_compute_received_quantity', store=False)
    product_uom_id = fields.Many2one('uom.uom', 'UoM', related='product_id.uom_id', store=True, readonly=True)
    source_location = fields.Many2one('stock.location', related='transfer_id.source_location', string="Source Location")
    destination_location = fields.Many2one('stock.location', related='transfer_id.source_location',
                                           string="Destination Location")
    sales_price = fields.Float(related='product_id.lst_price', readonly=False)
    total_price = fields.Float(string='Total Price')
    asc_id = fields.Many2one('misl.area.sales.center', string='ASC')
    asc_code = fields.Char('ASC Code', related='asc_id.code')
    zone_id = fields.Many2one('misl.zone', string='Zone', related='asc_id.zone_id', store=True)
    region_id = fields.Many2one('misl.region', string='Region', related='asc_id.region_id', store=True)
    roadmap_id = fields.Many2one('misl.roadmap', string='Roadmap', related='asc_id.roadmap_id', store=True)
    transfer_date = fields.Date(related='transfer_id.transfer_date', string='Transfer Date')
    semen_requisition_id = fields.Many2one('sales.requisition', string='Semen Requisition')
    semen_requisition_line_id = fields.Many2one('sales.requisition.line', string='Requisition Line')
    product_domain = fields.Binary('Product Domain', compute='_compute_product_domain')
    # transfer_demand_qty = fields.Float(string='Transfer Demand Quantity', compute='_compute_demand_qty')

    def _compute_transfer_quantity(self):
        for line in self:
            qty = 0.0
            outgoing_moves, incoming_moves = line._get_outgoing_incoming_moves()
            for move in outgoing_moves:
                qty += move.product_uom._compute_quantity(move.product_uom_qty, line.product_uom_id,
                                                          rounding_method='HALF-UP')
            for move in incoming_moves:
                qty -= move.product_uom._compute_quantity(move.product_uom_qty, line.product_uom_id,
                                                          rounding_method='HALF-UP')

            total_demand_qty = sum(self.env['transfer.distribution.line'].search([('transfer_id', '=', line.transfer_id.id), ('product_id', '=', line.product_id.id)]).mapped('demand_quantity'))
            if qty == 0:
                line.transfer_quantity = 0
            elif total_demand_qty <= qty:
                line.transfer_quantity = line.demand_quantity

            elif total_demand_qty > qty:
                total_assigned_qty = sum(self.env['transfer.distribution.line'].search([('transfer_id', '=', line.transfer_id.id), ('product_id', '=', line.product_id.id)]).mapped('transfer_quantity'))
                remaining_qty = total_demand_qty - total_assigned_qty
                line.transfer_quantity = line.demand_quantity if line.demand_quantity < remaining_qty else remaining_qty


    def _get_outgoing_incoming_moves(self):

        outgoing_moves = self.env['stock.move']
        incoming_moves = self.env['stock.move']
        if self.transfer_id.type == 'semen_distribution':
            picking_ids = self.env['stock.picking'].search([('transfer_id', '=', self.transfer_id.id), ('sales_requisition_id', '=', False), ('state', '!=', 'cancel')])

            moves = picking_ids.move_ids.filtered(
                lambda r: r.state == 'done' and not r.scrapped and self.product_id == r.product_id)

            for move in moves:
                if move.location_dest_id.warehouse_id.id == self.transfer_id.bull_warehouse_id.id:
                    incoming_moves |= move
                elif move.location_id.warehouse_id.id == self.transfer_id.bull_warehouse_id.id:
                    outgoing_moves |= move

        return outgoing_moves, incoming_moves

    @api.depends('transfer_id.type')
    def _compute_product_domain(self):
        for rec in self:
            if rec.transfer_id.type == 'semen_distribution':
                rec.product_domain = [('is_eligible_jss', '=', True)]
            else:
                rec.product_domain = [('is_ln2_product', '=', True)]

    # @api.depends('transfer_id.type')
    # def _compute_product_domain_ids(self):
    #     for rec in self:
    #         if rec.transfer_id.type == 'ln2_distribution':
    #             rec.product_domain_ids = self.env['product.product'].sudo().search([('is_ln2_product', '=', True)])
    #         elif rec.transfer_id.type == 'semen_distribution':
    #             rec.product_domain_ids = self.env['product.product'].sudo().search([('is_eligible_jss', '=', True)])

    @api.depends('demand_quantity', 'sales_price')
    def _compute_total_cost(self):
        for rec in self:
            if rec.demand_quantity or rec.sales_price:
                rec.total_price = rec.demand_quantity * rec.sales_price
            else:
                rec.total_price = 0.0

    @api.depends('transfer_id.picking_id.move_line_ids.quantity')
    def _compute_received_quantity(self):
        for rec in self:
            received_quantity = 0.0  # Initialize the received quantity for the current record

            # Check if the picking_id is defined
            if rec.transfer_id.picking_id:
                # Filter pickings where state == 'done'
                picking_lines = rec.transfer_id.picking_id.move_line_ids.filtered(
                    lambda m: m.state == 'done')

                # Loop through each line in the picking and accumulate the received quantity for matching products
                for line in picking_lines:
                    # Check if the product in the move line matches the product in the distribution line
                    if line.product_id == rec.product_id:
                        received_quantity += line.quantity  # Add the quantity received for this product

            rec.received_quantity = received_quantity

    # @api.depends('transfer_id.picking_id.move_line_ids.quantity')
    # def _compute_transfer_quantity(self):
    #     for rec in self:
    #         transfer_quantity = 0.0  # Initialize the transferred quantity for the current record
    #
    #         # Check if the picking_id is defined
    #         if rec.transfer_id.picking_id and rec.transfer_id.picking_id.state == 'done':
    #             # Filter pickings where state == 'done'
    #             picking_lines = rec.transfer_id.picking_id.move_line_ids.filtered(
    #                 lambda m: m.state == 'done')
    #
    #             # Loop through each line in the picking and accumulate the transferred quantity for matching products
    #             for line in picking_lines:
    #                 # Check if the product in the move line matches the product in the distribution line
    #                 if line.product_id == rec.product_id:
    #                     transfer_quantity += line.quantity  # Add the quantity transferred for this product
    #
    #         if rec.transfer_id.type == 'semen_distribution':
    #             rec.transfer_quantity = transfer_quantity
    #         else:
    #             rec.transfer_quantity = rec.demand_quantity

    @api.constrains('demand_quantity')
    def _check_demand_quantity(self):
        for rec in self:
            if rec.demand_quantity <= 0:
                raise UserError('Quantity must be greater than 0!')

    # @api.onchange('product_id')
    # def _onchange_product_id(self):
    #     if self.transfer_id.type == 'ln2_distribution' and self.product_id:
    #         if not self.transfer_id.asc_id:
    #             raise UserError(_('Please select an ASC!'))
    #
    #         number_of_aisp = self.transfer_id.asc_id.number_of_AISP
    #         number_of_semen_container = self.transfer_id.asc_id.number_of_semen_container
    #         ln2_at_aisp = self.env['ir.config_parameter'].sudo().get_param('brac_stock.allocated_ln2_for_aisp')
    #         ln2_at_asc = self.env['ir.config_parameter'].sudo().get_param('brac_stock.allocated_ln2_for_asc')
    #         evaporation_loss_aisp_percentage = float(
    #             self.env['ir.config_parameter'].sudo().get_param('brac_stock.aisp_evaporation_loss'))
    #         evaporation_loss_asc_percentage = float(
    #             self.env['ir.config_parameter'].sudo().get_param('brac_stock.asc_evaporation_loss'))
    #
    #         evaporation_loss_aisp = (number_of_aisp * float(ln2_at_aisp) * evaporation_loss_aisp_percentage)
    #         evaporation_loss_asc = (number_of_semen_container * float(ln2_at_asc) * evaporation_loss_asc_percentage)
    #
    #         quantity = ((number_of_aisp * float(ln2_at_aisp)) + float(evaporation_loss_aisp)) + \
    #                    ((number_of_semen_container * float(ln2_at_asc)) + float(evaporation_loss_asc))
    #
    #         # self.product_uom_qty = quantity
    #         self.demand_quantity = quantity


class TransferDistribution(models.Model):
    _name = 'transfer.distribution'
    _inherit = ['mail.thread', 'mail.activity.mixin', 'image.mixin']
    _description = 'Transfer Distribution'
    _order = 'id desc'

    name = fields.Char(string="Transfer Distribution Name", readonly=True, default='New', required=True,
                       copy=False)

    type = fields.Selection([('semen_distribution', 'Semen Distribution'), ('ln2_distribution', 'LN2 Distribution')],
                            string="Type", required=True, tracking=True)
    asc_id = fields.Many2one('misl.area.sales.center', string="Area Sales Center(ASC)", tracking=True)
    asc_zone_id = fields.Many2one('misl.zone', related='asc_id.zone_id', string="ASC Zone", tracking=True)
    asc_region_id = fields.Many2one('misl.region', related='asc_id.region_id', string="ASC Region", tracking=True)
    asc_roadmap_id = fields.Many2one('misl.roadmap', related='asc_id.roadmap_id', string="ASC Roadmap", tracking=True)
    asc_code = fields.Char('ASC Code', related='asc_id.code')
    bull_station_id = fields.Many2one('bull.station', string='Bull Station', tracking=True)

    asc_warehouse = fields.Many2one('stock.warehouse', related='asc_id.warehouse_id', string="ASC Warehouse")
    bull_warehouse_id = fields.Many2one('stock.warehouse', string="Source Warehouse")
    source_location = fields.Many2one('stock.location', string="Source Location", tracking=True,
                                      domain="[('warehouse_id', '=', bull_warehouse_id), ('usage', '=', 'internal')]")
    destination_location = fields.Many2one('stock.location', string="Destination Location", tracking=True,
                                           domain="[('id', 'in', location_domain_ids)]")

    partner_id = fields.Many2one('res.partner', related='asc_id.asm_id.user_id.partner_id', string="Partner",
                                 ondelete='cascade')
    zone_id = fields.Many2one('misl.zone', string="Zone", tracking=True)
    roadmap_id = fields.Many2one('misl.roadmap', string='Roadmap', tracking=True)
    region_id = fields.Many2one('misl.region', string="Region", tracking=True)
    transfer_date = fields.Date(string="Transfer Date", default=fields.Date.today(), required=True)
    request_date = fields.Date(string="Request Date", default=fields.Date.today())
    distribution_line_ids = fields.One2many('transfer.distribution.line', 'transfer_id', string="Distribution Lines",
                                            copy=True, auto_join=True)
    requisition_id = fields.Many2one('sales.requisition', string="Requisition")
    state = fields.Selection([('draft', 'Draft'), ('confirm', 'Confirm'), ('cancel', 'Cancelled')],
                             string="State", default='draft', readonly=True, tracking=True)
    ln2_distribution_type = fields.Selection([('to_da', 'To DA'), ('to_asc', 'To ASC'), ('asc_to_aisp', 'ASC to AISP')],
                                             string='LN2 Distribution Type', tracking=True)
    semen_distribution_type = fields.Selection([('to_da', 'To DA'), ('to_asc', 'To ASC')],
                                               string='Semen Distribution Type', tracking=True)
    picking_id = fields.Many2one('stock.picking', string="Picking", readonly=True)
    is_warehouse_readonly = fields.Boolean(string='Is Warehouse Readonly', default=False)
    delivery_agent_id = fields.Many2one('hr.employee', string='Distribution Assistant Name',
                                        domain="[('is_delivery_agent', '=', True)]",
                                        help='Name of the Distribution Assistant', tracking=True)
    delivery_agent_location_id = fields.Many2one('stock.location', related='delivery_agent_id.delivery_location_id',
                                                 string='Distribution Assistant Location',
                                                 tracking=True,
                                                 store=True)
    location_domain_ids = fields.Many2many('stock.location', compute='_compute_location_domain_ids')
    distribution_status = fields.Selection([('pending', 'Pending'), ('distributed', 'Distributed')],
                                           string="Distribution Status", default='pending',
                                           compute='_compute_distribution_status')
    qc_status = fields.Selection(
        [('qc_passed', 'QC Passed'), ('qc_pending', 'QC Pending'), ('qc_failed', 'QC Failed')],
        string="QC Status", default='qc_pending', compute='_compute_qc_status')
    allow_transfer = fields.Boolean(string='Allow Transfer', compute='_compute_allow_transfer')
    is_distribution_lines_generated = fields.Boolean(string='Is Distribution Lines Generated', default=False)
    receive_status = fields.Selection([('pending', 'Pending'), ('received', 'Received'), ('partially_received', 'Partially Received')], string="Receive Status",
                                      default='pending', compute='_compute_receive_status', store=False)
    distribution_id = fields.Many2one('transfer.distribution', string='Source Distribution')

    def _compute_receive_status(self):
        for rec in self:
            if rec.distribution_line_ids:
                for line in rec.distribution_line_ids:
                    if rec.type == 'semen_distribution':
                        if line.received_quantity == line.transfer_quantity or line.received_quantity > line.transfer_quantity:
                            rec.receive_status = 'received'
                        elif line.received_quantity == 0:
                            rec.receive_status = 'pending'
                        else:
                            rec.receive_status = 'partially_received'

                    elif rec.type == 'ln2_distribution':
                        if line.received_quantity == line.demand_quantity or line.received_quantity > line.demand_quantity:
                            rec.receive_status = 'received'
                        elif line.received_quantity == 0:
                            rec.receive_status = 'pending'
                        else:
                            rec.receive_status = 'partially_received'

            else:
                rec.receive_status = 'pending'

    def _compute_qc_status(self):
        for rec in self:
            transfer = self.env['stock.picking'].sudo().search([('transfer_id', '=', rec.id),
                                                                 ('sales_requisition_id', '=', False),
                                                                 ('state', '!=', 'cancel')], limit=1)

            if transfer:
                if transfer.state in ('assigned', 'waiting', 'confirmed', 'draft'):
                    rec.qc_status = 'qc_pending'
                elif transfer.state == 'qc_failed':
                    rec.qc_status = 'qc_failed'
                else:
                    rec.qc_status = 'qc_passed'
            else:
                rec.qc_status = 'qc_pending'

    def _compute_allow_transfer(self):
        for distribution in self:
            if distribution.type == 'semen_distribution':
                transfers = self.env['stock.picking'].sudo().search([('transfer_id', '=', distribution.id),
                                                              ('sales_requisition_id', '=', False),
                                                              ('state', '!=', 'cancel')])
                if len(transfers) > 0:
                    distribution.allow_transfer = False

                else:
                    distribution.allow_transfer = True

            else:
                if distribution.ln2_distribution_type == 'to_asc':
                    distribution.allow_transfer = False
                else:
                    transfers = self.env['stock.picking'].sudo().search([('transfer_id', '=', distribution.id),
                                                                  ('sales_requisition_id', '=', False),
                                                                  ('state', '!=', 'cancel')])
                    if len(transfers) > 0:
                        distribution.allow_transfer = False

                    else:
                        distribution.allow_transfer = True

    def _compute_distribution_status(self):
        for rec in self:
            transfers = self.env['stock.picking'].sudo().search([('transfer_id', '=', rec.id),
                                                                 ('sales_requisition_id', '=', False),
                                                                 ('state', '=', 'done')])

            rec.distribution_status = 'pending' if len(transfers) == 0 else 'distributed'
            # if rec.distribution_line_ids:
            #     if all(line.demand_quantity == line.transfer_quantity for line in rec.distribution_line_ids):
            #         rec.distribution_status = 'distributed'
            #     else:
            #         rec.distribution_status = 'pending'
            # else:
            #     rec.distribution_status = 'pending'

    def button_cancel(self):
        for rec in self:
            rec.state = 'cancel'

    def button_generate_distribution_line(self):
        self.ensure_one()

        if not self.zone_id or not self.region_id or not self.roadmap_id:
            raise UserError(_("Please select Zone, Region, and Roadmap before generating distribution lines!"))

        self.distribution_line_ids.sudo().unlink()

        ln2_products = self.env['product.product'].sudo().search([('is_ln2_product', '=', True)])

        matching_ascs = self.env['misl.area.sales.center'].sudo().search([
            ('zone_id', '=', self.zone_id.id),
            ('region_id', '=', self.region_id.id),
            ('roadmap_id', '=', self.roadmap_id.id),
        ])

        distribution_lines = []
        for asc in matching_ascs:
            for product in ln2_products:
                distribution_lines.append((0, 0, {
                    'transfer_id': self.id,
                    'product_id': product.id,
                    'asc_id': asc.id,
                    'demand_quantity': 1.0,
                }))

        if distribution_lines:
            self.update({'distribution_line_ids': distribution_lines, 'is_distribution_lines_generated': True})
        else:
            raise UserError(_("No matching distribution lines were found for the selected zone, region, and roadmap!"))

    def generate_da_transfer(self):
        if any(rec.state != 'confirm' for rec in self):
            raise UserError(_("You can only generate a DA transfer for a confirmed transfer distribution!"))

        return {
            'type': 'ir.actions.act_window',
            'name': 'Generate DA Transfer',
            'view_mode': 'form',
            'res_model': 'ln2.transfer.wizard',
            'target': 'new',
            'context': {
                'default_distribution_ids': [(6, 0, self.ids)],
                'active_ids': self.ids,
            },
        }

    @api.depends('bull_warehouse_id', 'asc_warehouse')
    def _compute_location_domain_ids(self):
        for rec in self:
            # Initialize an empty domain list
            location_domain = []

            # Add locations of the bull_warehouse_id, if selected
            if rec.bull_warehouse_id:
                location_domain += self.env['stock.location'].sudo().search(
                    [('warehouse_id', '=', rec.bull_warehouse_id.id), ('usage', '=', 'internal')]
                ).ids

            # Add locations of the asc_warehouse, if selected
            if rec.asc_warehouse:
                location_domain += self.env['stock.location'].sudo().search(
                    [('warehouse_id', '=', rec.asc_warehouse.id), ('usage', '=', 'internal')]
                ).ids

            # Assign the combined location domain to location_domain_ids
            rec.location_domain_ids = [(6, 0, location_domain)]

    @api.onchange('bull_station_id')
    def _onchange_bull_station_id(self):
        for rec in self:
            if rec.bull_station_id and rec.type == 'semen_distribution':
                rec.bull_warehouse_id = rec.bull_station_id.warehouse_id.id
                rec.is_warehouse_readonly = True
            else:
                rec.bull_warehouse_id = False
                rec.is_warehouse_readonly = False

    @api.onchange('type', 'ln2_distribution_type')
    def _onchange_ln2_distribution_type(self):
        # [FIX ME]
        if self.type == 'ln2_distribution':
            if self.ln2_distribution_type == 'to_asc':
                self.destination_location = self.asc_id.warehouse_id.lot_stock_id.id
                self.source_location = False
            elif self.ln2_distribution_type == 'asc_to_aisp':
                self.destination_location = self.env['stock.location'].sudo().search([('usage', '=', 'customer')],
                                                                                     limit=1)
                self.source_location = self.asc_id.warehouse_id.lot_stock_id.id
        else:
            self.destination_location = False
            self.source_location = False

    @api.onchange('asc_id')
    def _onchange_asc_id(self):
        # [FIX ME]
        if self.asc_id and self.type == 'ln2_distribution':
            if self.ln2_distribution_type == 'to_asc':
                self.destination_location = self.asc_id.warehouse_id.lot_stock_id.id
                self.source_location = False
            elif self.ln2_distribution_type == 'asc_to_aisp':
                self.destination_location = self.env['stock.location'].sudo().search([('usage', '=', 'customer')],
                                                                                     limit=1)
                self.source_location = self.asc_id.warehouse_id.lot_stock_id.id
        if self.asc_id and self.type == 'semen_distribution' and self.semen_distribution_type == 'to_asc':
            self.destination_location = self.asc_id.warehouse_id.lot_stock_id.id

    @api.onchange('bull_warehouse_id')
    def _onchange_bull_warehouse_id(self):
        # [FIX ME]
        if self.bull_warehouse_id:
            if self.semen_distribution_type == 'to_da' or self.ln2_distribution_type == 'to_da':
                self.source_location = self.bull_warehouse_id.lot_stock_id.id
                self.destination_location = self.env['stock.location'].sudo().search(
                    [('warehouse_id', '=', self.bull_warehouse_id.id), ('is_da_location', '=', True)], limit=1).id
            elif self.semen_distribution_type == 'to_asc':
                self.source_location = self.env['stock.location'].sudo().search(
                    [('warehouse_id', '=', self.bull_warehouse_id.id), ('is_da_location', '=', True)], limit=1).id

    # @api.onchange('type')
    # def _onchange_type(self):
    #     if self.type == 'ln2_distribution':
    #         return {
    #             'warning': {
    #                 'title': _("Warning"),
    #                 'message': 'You are distributing Liquid Nitrogen! So please select an ASC and Distribution Type!'
    #                            ' Thank You!',
    #             }
    #         }

    @api.model
    def create(self, vals):
        vals['name'] = self.env['ir.sequence'].next_by_code('sales.distribution.name') or 'New'
        return super(TransferDistribution, self).create(vals)

    def action_approve(self):
        self.ensure_one()
        if self.state != 'draft':
            raise UserError(_("You can only approve an draft distribution."))

        if not self.distribution_line_ids:
            raise UserError(_("Please add distribution lines to confirm!"))

        self.write({'state': 'confirm'})

    def action_generate_picking(self):
        self.ensure_one()
        if self.state != 'confirm':
            raise UserError(_("You can only generate a picking from a confirmed distribution."))

        # if self.picking_id:
        #     raise UserError(_("Picking has already been generated for this distribution."))

        # if not self.bull_station_id:
        #     raise UserError(_("Please select a Bull Station to create Transfer!"))

        if not self.source_location:
            raise UserError(_("Please select Source location!"))

        # if not self.destination_location:
        #     raise UserError(_('Please select Destination location!'))
        # Prepare picking order line data based on requisition lines

        if self.type == 'semen_distribution':
            warehouse = self.source_location.warehouse_id
            source_location = self.source_location
            destination_location = self.delivery_agent_location_id
        elif self.type == 'ln2_distribution' and self.ln2_distribution_type == 'to_da':
            warehouse = self.bull_warehouse_id
            source_location = self.source_location
            destination_location = self.delivery_agent_location_id
        elif self.type == 'ln2_distribution' and self.ln2_distribution_type == 'to_asc':
            warehouse = self.delivery_agent_location_id.warehouse_id
            source_location = self.delivery_agent_location_id
            destination_location = self.asc_id.warehouse_id.lot_stock_id

        dist_line_obj = {}

        picking_lines = []

        for line in self.distribution_line_ids:
            if line.product_id.id not in dist_line_obj:
                dist_line_obj[line.product_id.id] = {'name': line.product_id.name,
                                                     'product_id': line.product_id.id,
                                                     'product_uom_qty': line.demand_quantity,
                                                     'quantity': line.demand_quantity,
                                                     'location_id': source_location.id,
                                                     'location_dest_id': destination_location.id
                                                     }
            else:
                dist_line_obj[line.product_id.id]['product_uom_qty'] += line.demand_quantity
                dist_line_obj[line.product_id.id]['quantity'] += line.demand_quantity

        for line in dist_line_obj:
            picking_lines.append((0, 0, {
                'name': dist_line_obj[line].get('name'),
                'product_id': dist_line_obj[line].get('product_id'),
                'product_uom_qty': dist_line_obj[line].get('product_uom_qty'),
                'quantity': dist_line_obj[line].get('product_uom_qty'),
                'location_id': source_location.id,
                'location_dest_id':  destination_location.id,
            }))
        # Create the picking record
        picking_vals = {
            'partner_id': self.partner_id.id,
            'location_id': source_location.id,
            'location_dest_id': destination_location.id,
            'picking_type_id': self.env['stock.picking.type'].sudo().search(
                [('code', '=', 'internal'), ('warehouse_id', '=', warehouse.id)],
                limit=1).id,
            'move_ids_without_package': picking_lines,
            'transfer_id': self.id,
            'origin': self.name,
            'scheduled_date': fields.Datetime.now()
        }
        picking = self.env['stock.picking'].sudo().create(picking_vals)
        picking.action_toggle_is_locked()

        if self.type == 'semen_distribution' and self.semen_distribution_type == 'to_da':
            picking.is_semen_distribution_to_da = True
        if self.type == 'semen_distribution' and self.semen_distribution_type == 'to_asc':
            picking.is_semen_distribution_to_asc = True
        if self.type == 'ln2_distribution' and self.ln2_distribution_type == 'to_da':
            picking.is_ln2_distribution_to_da = True

        # Link the generated picking to the requisition
        self.picking_id = picking.id
        return {
            'name': _('Stock Picking'),
            'view_type': 'form',
            'view_mode': 'form',
            'res_model': 'stock.picking',
            'type': 'ir.actions.act_window',
            'res_id': picking.id,
        }

    def action_view_distribution_picking(self):
        self.ensure_one()
        action = {
            'name': _('Stock Picking'),
            'type': 'ir.actions.act_window',
            'res_model': 'stock.picking',
            'view_mode': 'tree,form',
            'domain': [('transfer_id', '=', self.id)],
            'context': dict(create=False),
        }
        return action
