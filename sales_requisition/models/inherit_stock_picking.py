from odoo import api, fields, models, _
from odoo.exceptions import UserError


class StockPicking(models.Model):
    _inherit = 'stock.picking'

    transfer_id = fields.Many2one('transfer.distribution', string="Transfer")
    sales_requisition_id = fields.Many2one('sales.requisition', string="Requisition")
    bull_station_id = fields.Many2one('bull.station', string='Bull Station')
    is_semen_distribution_to_da = fields.Boolean(string='Is Semen Distribution', default=False)
    is_semen_distribution_to_asc = fields.Boolean(string='Is Semen Distribution', default=False)
    state = fields.Selection(selection_add=[('qc_passed', 'QC Passed'), ('qc_failed', 'QC Failed'),
                                            ('src_confirm', 'Source Confirm'), ('dst_confirm', 'Destination Confirm'),
                                            ("done",)], ondelete={'qc_passed': 'cascade', 'qc_failed': 'cascade',
                                                                  'src_confirm': 'cascade', 'dst_confirm': 'cascade'})
    evaporation_loss_id = fields.Many2one('evaporation.loss', string='Evaporation Loss Ref.')

    def button_post_thaw_motility(self):
        quality_check_obj = self.env['quality.check']
        team_id = self.env['quality.alert.team'].sudo().search([], limit=1).id
        test_type = self.env['quality.point.test_type'].sudo().search([('technical_name', '=', 'passfail')], limit=1).id

        quality_checks = []

        for picking in self:
            existing_qcs = quality_check_obj.sudo().search([('picking_id', '=', picking.id)])
            if existing_qcs:
                raise UserError(_("Quality Checks have already been generated for this transfer!"))

            qc_type = 'post_thaw_motility'

            for move in picking.move_ids_without_package:
                quality_check = quality_check_obj.sudo().create({
                    'qc_type': qc_type,
                    'picking_id': picking.id,  # Link to this picking id
                    'measure_on': 'product',  # Assuming 'operation' is the correct measure_on value
                    'team_id': team_id,
                    'post_thaw_initial_qty': move.quantity,  # Quantity from the stock picking line
                    'product_id': move.product_id.id,  # Assign the product from the stock move
                    'test_type_id': test_type,
                })

                quality_checks.append(quality_check.id)


    def confirm_source(self):
        user = self.env.user
        for rec in self:
            if rec.location_id.warehouse_id.id not in user.allowed_warehouse_ids:
                raise UserError(_("You do not have access to confirm this warehouse transfer!"))

            if rec.is_semen_distribution_to_da and rec.state == 'qc_passed':
                rec.state = 'src_confirm'
            elif not rec.is_semen_distribution_to_da or rec.state == 'assigned':
                rec.state = 'src_confirm'


    def confirm_destination(self):
        user = self.env.user
        for rec in self:
            if rec.location_dest_id.warehouse_id.id not in user.allowed_warehouse_ids:
                raise UserError(_("You do not have access to confirm this destination warehouse transfer!"))

            if rec.state == 'src_confirm':
                rec.state = 'dst_confirm'

    def button_validate(self):
        # Call the super method to perform the default validation
        res = super(StockPicking, self).button_validate()

        # Only execute if it's a semen distribution to DA
        if self.is_semen_distribution_to_da:
            transfer_id = self.transfer_id
            if not transfer_id:
                raise UserError(_("This picking is not linked to any transfer distribution!"))

            # Group distribution lines by requisition ID
            requisition_lines = {}
            for line in transfer_id.distribution_line_ids:
                if line.semen_requisition_id not in requisition_lines:
                    requisition_lines[line.semen_requisition_id] = []
                requisition_lines[line.semen_requisition_id].append(line)

            # Create a stock picking for each unique requisition ID
            for requisition_id, lines in requisition_lines.items():
                picking_lines = []
                for line in lines:
                    picking_lines.append((0, 0, {
                        'name': line.product_id.name,
                        'product_id': line.product_id.id,
                        'product_uom_qty': line.demand_quantity,
                        'quantity': line.demand_quantity,
                        'location_id': self.transfer_id.delivery_agent_location_id.id,
                        'location_dest_id': line.asc_id.warehouse_id.lot_stock_id.id,
                        'requisition_line_id': line.semen_requisition_line_id.id
                    }))

                # Create the picking record
                picking_vals = {
                    'location_id': self.transfer_id.delivery_agent_location_id.id,
                    'location_dest_id': line.asc_id.warehouse_id.lot_stock_id.id,
                    'picking_type_id': self.picking_type_id.id,
                    'move_ids_without_package': picking_lines,
                    'transfer_id': transfer_id.id,
                    'origin': self.name,
                    'scheduled_date': fields.Date.context_today(self),
                    'sales_requisition_id': line.semen_requisition_id.id,  # Set the sales requisition ID
                }

                self.env['stock.picking'].sudo().create(picking_vals)

        return res


class StockMove(models.Model):
    _inherit = 'stock.move'
    requisition_line_id = fields.Many2one('sales.requisition.line')