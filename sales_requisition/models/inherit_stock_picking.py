from odoo import api, fields, models, _
from odoo.exceptions import UserError


class StockPicking(models.Model):
    _inherit = 'stock.picking'

    transfer_id = fields.Many2one('transfer.distribution', string="Transfer")
    sales_requisition_id = fields.Many2one('sales.requisition', string="Requisition")
    bull_station_id = fields.Many2one('bull.station', string='Bull Station')
    is_semen_distribution_to_da = fields.Boolean(string='Is Semen Distribution', default=False)
    is_semen_distribution_to_asc = fields.Boolean(string='Is Semen Distribution', default=False)
    is_ln2_distribution_to_da = fields.Boolean(string='Is LN2 Distribution to DA', default=False)
    state = fields.Selection(selection_add=[('qc_passed', 'QC Passed'), ('qc_failed', 'QC Failed'),
                                            ('src_confirm', 'Source Confirm'), ('dst_confirm', 'Destination Confirm'),
                                            ("done",)], ondelete={'qc_passed': 'cascade', 'qc_failed': 'cascade',
                                                                  'src_confirm': 'cascade', 'dst_confirm': 'cascade'})
    evaporation_loss_id = fields.Many2one('evaporation.loss', string='Evaporation Loss Ref.')
    source_confirm_date = fields.Date(string='Source Confirm Date', tracking=True)
    is_picking_readonly = fields.Boolean(string='Is Picking Readonly', default=False)
    is_source_confirm_button_invisible = fields.Boolean(string='Is Source Confirm Button Invisible', default=False,
                                                        compute='_compute_is_source_confirm_button_invisible')
    material_consumption_id = fields.Many2one('material.consumption', string='Material Consumption')

    def _compute_is_source_confirm_button_invisible(self):
        for picking in self:
            if picking.picking_type_id.code == 'internal' and picking.is_semen_distribution_to_da:
                quality_checks = self.env['quality.check'].sudo().search([('picking_id', '=', picking.id)])
                if all(qc.quality_state == 'pass' for qc in quality_checks) and picking.state == 'qc_passed':
                    picking.is_source_confirm_button_invisible = False
                else:
                    picking.is_source_confirm_button_invisible = True

            elif picking.picking_type_id.code == 'internal' and picking.state == 'assigned':
                picking.is_source_confirm_button_invisible = False
            else:
                picking.is_source_confirm_button_invisible = True


    def button_post_thaw_motility(self):
        quality_check_obj = self.env['quality.check']
        team_id = self.env['quality.alert.team'].sudo().search([], limit=1).id
        test_type = self.env['quality.point.test_type'].sudo().search([('technical_name', '=', 'passfail')], limit=1).id

        quality_checks = []

        for picking in self:

            # adding quantity validation in post thaw motility
            if picking.picking_type_id.code in ['internal', 'outgoing'] and picking.location_id.usage == 'internal':
                for line in picking.move_line_ids:
                    lot = line.lot_id
                    if not lot:
                        available_qty = line.product_id.with_context(location=picking.location_id.id).qty_available
                    else:
                        available_qty = line.product_id.with_context(location=picking.location_id.id,
                                                                     lot_id=line.lot_id.id).qty_available

                    if available_qty < line.quantity:
                        raise UserError(_(
                            "The product '%s' '%s' is not available as the required quantity at the location '%s'.\n") % (
                                        line.product_id.display_name, line.lot_id.name or '', picking.location_id.display_name))

            existing_qcs = quality_check_obj.sudo().search([('picking_id', '=', picking.id)])
            if existing_qcs:
                raise UserError(_("Quality Checks have already been generated for this transfer!"))

            for rec in picking.move_ids_without_package:
                if rec.product_uom_qty != rec.quantity:
                    raise UserError(_('The Demand quantity must match the quantity of the product '))

            qc_type = 'post_thaw_motility'

            for move in picking.move_line_ids:
                if move.product_id.tracking == 'lot' and not move.lot_id:
                    raise UserError(_("Please assign lot / bull id for the products!"))

                quality_check = quality_check_obj.sudo().create({
                    'qc_type': qc_type,
                    'picking_id': picking.id,
                    'measure_on': 'move_line',
                    'team_id': team_id,
                    'post_thaw_initial_qty': move.quantity,
                    'product_id': move.product_id.id,
                    'lot_id': move.lot_id.id,
                    'animal_id': move.lot_id.animal_id.id,
                    'test_type_id': test_type,
                    'post_thaw_date': fields.Date.context_today(self),
                })

                quality_checks.append(quality_check.id)

            picking.is_picking_readonly = True


    def confirm_source(self):
        user = self.env.user
        for rec in self:
            if not user.has_group('base.group_erp_manager') and rec.location_id.warehouse_id.id not in user.allowed_warehouse_ids:
                raise UserError(_("You do not have access to confirm this warehouse transfer!"))

            # if rec.picking_type_id.code in ['internal', 'outgoing'] and rec.location_id.usage == 'internal':
            #     for line in rec.move_line_ids:
            #         lot = line.lot_id
            #         if not lot:
            #             available_qty = line.product_id.with_context(location=rec.location_id.id).qty_available
            #             # actual_available_qty = available_qty + line.quantity
            #         else:
            #             available_qty = line.product_id.with_context(location=rec.location_id.id,
            #                                                          lot_id=line.lot_id.id).qty_available
            #             # actual_available_qty = available_qty + line.quantity
            #
            #         if available_qty < line.quantity:
            #             raise UserError(_(
            #                 "The product '%s' is not available in the required quantity at the location '%s'.\n") % (
            #                             line.product_id.display_name, rec.location_id.display_name))
            if rec.is_semen_distribution_to_da and rec.state == 'qc_passed':
                rec.state = 'src_confirm'
                rec.source_confirm_date = fields.Date.context_today(self)
            elif not rec.is_semen_distribution_to_da or rec.state == 'assigned':
                rec.state = 'src_confirm'
                rec.source_confirm_date = fields.Date.context_today(self)



    def confirm_destination(self):
        user = self.env.user
        for rec in self:
            if not user.has_group('base.group_erp_manager') and rec.location_dest_id.warehouse_id.id not in user.allowed_warehouse_ids:
                raise UserError(_("You do not have access to confirm this destination warehouse transfer!"))

            if rec.state == 'src_confirm':
                rec.state = 'dst_confirm'

    def button_validate(self):
        # Call the super method to perform the default validation
        res = super(StockPicking, self).button_validate()

        if isinstance(res, bool):

        # Only execute if it's a semen distribution to DA
            for rec in self:
                if rec.is_semen_distribution_to_da:
                    transfer_id = rec.transfer_id
                    if not transfer_id:
                        raise UserError(_("This picking is not linked to any transfer distribution!"))

                    requisition_lines = {}
                    for line in rec.transfer_id.distribution_line_ids:
                        if line.semen_requisition_id not in requisition_lines:
                            requisition_lines[line.semen_requisition_id] = []

                        requisition_lines[line.semen_requisition_id].append(line)

                    for requisition_id, lines in requisition_lines.items():
                        picking_vals = {'location_id': rec.location_dest_id.id,
                                        'location_dest_id': requisition_id.asc_id.warehouse_id.lot_stock_id.id,
                                        'picking_type_id': rec.picking_type_id.id, 'transfer_id': transfer_id.id,
                                        'origin': rec.name,
                                        'scheduled_date': fields.Date.context_today(self),
                                        'sales_requisition_id': requisition_id.id,
                                        'move_ids_without_package': [(0, 0, {
                                        'name': line.product_id.display_name,
                                        'product_id': line.product_id.id,
                                        'product_uom_qty': line.demand_quantity,
                                        'location_id': rec.location_dest_id.id,
                                        'location_dest_id': requisition_id.asc_id.warehouse_id.lot_stock_id.id,
                            }) for line in lines]}
                        picking = self.sudo().env['stock.picking'].create(picking_vals)
                        picking.action_assign()

                    # Group distribution lines by requisition ID
                    # requisition_lines = {}
                    # for line in transfer_id.distribution_line_ids:
                    #     if line.semen_requisition_id not in requisition_lines:
                    #         requisition_lines[line.semen_requisition_id] = []
                    #     requisition_lines[line.semen_requisition_id].append(line)
                    #
                    # product_lot_map = {}
                    # for move_line in rec.move_line_ids:
                    #     if move_line.lot_id:
                    #         product_lot_map.setdefault(move_line.product_id.id, []).append(move_line.lot_id.id)
                    #     else:
                    #         product_lot_map.setdefault(move_line.product_id.id, []).append(None)

                    # Create a stock picking for each unique requisition ID
                    # for requisition_id, lines in requisition_lines.items():
                    #     picking_lines = []
                    #     for line in lines:
                    #         lot_ids = product_lot_map.get(line.product_id.id, [])
                    #         for lot_id in lot_ids:
                    #             for move_line in rec.move_line_ids:
                    #                 if (move_line.lot_id.id == lot_id or lot_id is None) and move_line.product_id.id == line.product_id.id:
                    #                     picking_lines.append((0, 0, {
                    #                         'lot_id': lot_id,
                    #                         'product_id': line.product_id.id,
                    #                         # 'product_uom_qty': line.demand_quantity,
                    #                         'quantity': move_line.quantity,
                    #                         'product_uom_id': line.product_uom_id.id,
                    #                         'location_id': rec.transfer_id.delivery_agent_location_id.id,
                    #                         'location_dest_id': line.asc_id.warehouse_id.lot_stock_id.id,
                    #                         'requisition_line_id': line.semen_requisition_line_id.id
                    #                     }))
                    #
                    #     # Create the picking record
                    #     picking_vals = {
                    #         'location_id': rec.transfer_id.delivery_agent_location_id.id,
                    #         'location_dest_id': line.asc_id.warehouse_id.lot_stock_id.id,
                    #         'picking_type_id': rec.picking_type_id.id,
                    #         'move_line_ids': picking_lines,
                    #         'transfer_id': transfer_id.id,
                    #         'origin': rec.name,
                    #         'scheduled_date': fields.Date.context_today(self),
                    #         'sales_requisition_id': line.semen_requisition_id.id,  # Set the sales requisition ID
                    #     }
                    #
                    #     self.env['stock.picking'].sudo().create(picking_vals)


                if rec.is_ln2_distribution_to_da:
                    transfer_id = rec.transfer_id
                    if not transfer_id:
                        raise UserError(_("This picking is not linked to any transfer distribution!"))

                    for line in transfer_id.distribution_line_ids:
                        if transfer_id.type == 'ln2_distribution' and transfer_id.ln2_distribution_type == 'to_da':
                            asc_id = line.asc_id

                            if not asc_id or not asc_id.warehouse_id or not transfer_id.bull_warehouse_id:
                                raise UserError(
                                    _("ASC, ASC's warehouse, or Bull Warehouse is not defined for this transfer distribution."))

                            new_distribution = self.env['transfer.distribution'].sudo().create({
                                'type': 'ln2_distribution',
                                'ln2_distribution_type': 'to_asc',
                                'asc_id': asc_id.id,
                                'bull_warehouse_id': transfer_id.bull_warehouse_id.id,
                                'delivery_agent_id': transfer_id.delivery_agent_id.id,
                                'delivery_agent_location_id': transfer_id.delivery_agent_id.delivery_location_id.id,
                                'source_location': transfer_id.delivery_agent_id.delivery_location_id.id,
                                'destination_location': asc_id.warehouse_id.lot_stock_id.id,
                                'distribution_id': transfer_id.id
                            })

                            distribution_lines = []

                            distribution_lines.append((0, 0, {
                                'transfer_id': new_distribution.id,
                                'product_id': line.product_id.id,
                                'demand_quantity': line.demand_quantity,
                                'asc_id': asc_id.id,
                            }))

                            new_distribution.update({'distribution_line_ids': distribution_lines})

                            new_distribution.sudo().action_approve()
                            new_distribution.sudo().action_generate_picking()

        return res


class StockReturnPicking(models.TransientModel):
    _inherit = 'stock.return.picking'

    def create_returns(self):
        res = super().create_returns()

        active_model = self.env.context.get('active_model')
        active_id = self.env.context.get('active_id')
        picking = self.env[active_model].sudo().browse(active_id)

        if picking.is_semen_distribution_to_da and res.get('res_id'):
            return_picking = self.env['stock.picking'].sudo().browse(res['res_id'])
            return_picking.write({'is_semen_distribution_to_da': False,
                                  'is_picking_readonly': False})
        if picking.is_ln2_distribution_to_da and res.get('res_id'):
            return_picking = self.env['stock.picking'].sudo().browse(res['res_id'])
            return_picking.write({'is_ln2_distribution_to_da': False})

        return res


class StockMove(models.Model):
    _inherit = 'stock.move'

    requisition_line_id = fields.Many2one('sales.requisition.line')
    semen_requisition_id = fields.Many2one('sales.requisition', related='requisition_line_id.requisition_id')
    asc_id = fields.Many2one('misl.area.sales.center', related='semen_requisition_id.asc_id')

class StockMoveLine(models.Model):
    _inherit = 'stock.move.line'

    requisition_line_id = fields.Many2one('sales.requisition.line')
    semen_requisition_id = fields.Many2one('sales.requisition', related='requisition_line_id.requisition_id')
    asc_id = fields.Many2one('misl.area.sales.center', related='semen_requisition_id.asc_id')
