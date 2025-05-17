from odoo import models, fields, api, _
from datetime import datetime, timedelta


class SupplyChainStockReportWizard(models.TransientModel):
    _name = 'supply.chain.stock.report.wizard'
    _description = 'Supply Chain Stock Report Wizard'

    from_date = fields.Date(string='Date From', required=True)
    to_date = fields.Date(string="To Date", required=True)
    product_ids = fields.Many2many('product.product', string='Products')
    bull_station_id = fields.Many2one('bull.station', string='Bull Station')

    def _get_detailed_report_data(self):
        report_data = []
        date_from = datetime.combine(self.from_date, datetime.min.time())
        date_to = datetime.combine(self.to_date, datetime.max.time())

        if self.product_ids:
            products = self.env['product.product'].sudo().search([('id', 'in', self.product_ids.ids)])
        else:
            products = self.env['product.product'].sudo().search([])

        for product in products:
            # opening_qty = product.with_context(to_date=date_from, location=self.bull_station_id.warehouse_id.lot_stock_id.id).qty_available

            move_line = self.env['stock.move.line'].sudo()

            lab_location = self.bull_station_id.warehouse_id.lab_location_id
            da_locations = self.env['stock.location'].sudo().search([('is_da_location', '=', True)])
            asc_locations = self.env['stock.location'].sudo().search([('is_asc_location', '=', True)])
            other_bull_station = self.env['bull.station'].search([('id', '!=', self.bull_station_id.id)], limit=1)
            other_bull_warehouse = other_bull_station.warehouse_id
            other_lab_location = other_bull_warehouse.lab_location_id
            adjustment_locations = self.env['stock.location'].sudo().search([('usage', '=', 'inventory'),
                                                                            ('scrap_location', '=', False)])

            opening_in = sum(move_line.search([('product_id', '=', product.id),
                                               ('location_dest_id', '=', self.bull_station_id.warehouse_id.lot_stock_id.id),
                                               ('date', '<=', date_from),
                                               ('state', '=', 'done')]).mapped('quantity'))

            opening_out = sum(move_line.search([('product_id', '=', product.id),
                                                ('location_id', '=', self.bull_station_id.warehouse_id.lot_stock_id.id),
                                                ('date', '<=', date_from),
                                                ('state', '=', 'done')]).mapped('quantity'))

            opening_qty = opening_in - opening_out

            receive_from_lab_moves = move_line.search(
                [('product_id', '=', product.id),('location_id', 'in', lab_location.ids), ('date', '>=', date_from),
                 ('date', '<=', date_to), ('state', '=', 'done'),
                 ('location_dest_id', '=', self.bull_station_id.warehouse_id.lot_stock_id.id)])

            return_asc_moves = move_line.search(
                [('product_id', '=', product.id),('location_id', 'in', asc_locations.ids),
                 ('date', '>=', date_from), ('date', '<=', date_to), ('state', '=', 'done'),
                 ('location_dest_id', '=', self.bull_station_id.warehouse_id.lot_stock_id.id)])

            return_da_moves = move_line.search(
                [('product_id', '=', product.id),('location_id', 'in', da_locations.ids),
                 ('date', '>=', date_from), ('date', '<=', date_to), ('state', '=', 'done'),
                 ('location_dest_id', '=', self.bull_station_id.warehouse_id.lot_stock_id.id)])

            da_moves = move_line.search(
                [('product_id', '=', product.id),
                 ('location_id', '=', self.bull_station_id.warehouse_id.lot_stock_id.id), ('date', '>=', date_from),
                 ('date', '<=', date_to), ('state', '=', 'done'),
                 ('location_dest_id', 'in', da_locations.ids)])

            asc_moves = move_line.search([('product_id', '=', product.id),
                                          ('location_id', '=', self.bull_station_id.warehouse_id.lot_stock_id.id),
                                          ('date', '>=', date_from), ('date', '<=', date_to), ('state', '=', 'done'),
                                          ('location_dest_id', 'in', asc_locations.ids)])

            receive_from_other_bull_station = move_line.search(
                [('product_id', '=', product.id), ('location_id', '=', other_bull_warehouse.lot_stock_id.id),
                 ('date', '>=', date_from), ('date', '<=', date_to),
                 ('state', '=', 'done'),
                 ('location_dest_id', '=', self.bull_station_id.warehouse_id.lot_stock_id.id)])

            receive_from_other_lab_moves = move_line.search([('product_id', '=', product.id),
                                                             ('location_id', '=', other_lab_location.id),
                                                             ('date', '>=', date_from), ('date', '<=', date_to),
                                                             ('state', '=', 'done'),
                                                             ('location_dest_id', '=',
                                                              self.bull_station_id.warehouse_id.lot_stock_id.id)])

            distribution_to_other_bull_station_moves = move_line.search(
                [('product_id', '=', product.id), ('location_id', '=', self.bull_station_id.warehouse_id.lot_stock_id.id),
                 ('date', '>=', date_from), ('date', '<=', date_to),
                 ('state', '=', 'done'),
                 ('location_dest_id', '=', other_bull_warehouse.lot_stock_id.id)])

            qc_check_qty = sum(self.env['quality.check'].sudo().search([('qc_type', '=', 'post_thaw_motility'),
                                                                 ('product_id', '=', product.id),
                                                                 ('post_thaw_date', '>=', date_from),
                                                                 ('post_thaw_date', '<=', date_to),
                                                                 ('picking_id.location_id', '=', self.bull_station_id.warehouse_id.lot_stock_id.id),
                                                                 ('quality_state', '!=', 'none')]).mapped('post_thaw_total_loss'))

            ncp_qty = sum(move_line.search([('product_id', '=', product.id), ('is_ncp_move', '=', True),
                                            ('date', '>=', date_from), ('date', '<=', date_to), ('state', '=', 'done'),
                                            ('location_id', '=', self.bull_station_id.warehouse_id.lot_stock_id.id)]).mapped('quantity'))

            positive_adjustment = move_line.search([('product_id', '=', product.id), ('location_id', 'in', adjustment_locations.ids),
                                                    ('date', '>=', date_from), ('date', '<=', date_to), ('state', '=', 'done'),
                                                    ('location_dest_id', '=', self.bull_station_id.warehouse_id.lot_stock_id.id),
                                                    ('is_ncp_move', '=', False)])

            negative_adjustment = move_line.search([('product_id', '=', product.id), ('location_id', '=', self.bull_station_id.warehouse_id.lot_stock_id.id),
                                                    ('date', '>=', date_from), ('date', '<=', date_to), ('state', '=', 'done'),
                                                    ('location_dest_id', 'in', adjustment_locations.ids), ('is_ncp_move', '=', False)])

            positive_adjustment_qty = sum(positive_adjustment.mapped('quantity'))
            negative_adjustment_qty = sum(negative_adjustment.mapped('quantity'))

            total_adjustment_qty = positive_adjustment_qty - negative_adjustment_qty

            receive_from_lab_qty = sum(receive_from_lab_moves.mapped('quantity'))
            da_moves_qty = sum(da_moves.mapped('quantity'))
            asc_moves_qty = sum(asc_moves.mapped('quantity'))
            # total_distribution_to_asc = da_moves_qty + asc_moves_qty
            receive_from_other_bull_station_qty = sum(receive_from_other_bull_station.mapped('quantity'))
            receive_from_other_lab_qty = sum(receive_from_other_lab_moves.mapped('quantity'))
            distribution_to_other_bull_station_qty = sum(distribution_to_other_bull_station_moves.mapped('quantity'))
            total_receive_from_other_bull_station = receive_from_other_bull_station_qty + receive_from_other_lab_qty
            total_return = sum(return_da_moves.mapped('quantity')) + sum(return_asc_moves.mapped('quantity'))
            total_distribution_to_asc = da_moves_qty + asc_moves_qty - total_return
            # closing_qty = (opening_qty + receive_from_lab_qty + total_receive_from_other_bull_station + total_adjustment_qty -
            #                total_distribution_to_asc - distribution_to_other_bull_station_qty - qc_check_qty - ncp_qty)
            closing_in = sum(move_line.search([('product_id', '=', product.id),
                                               ('location_dest_id', '=', self.bull_station_id.warehouse_id.lot_stock_id.id),
                                               ('date', '<=', date_to),
                                               ('state', '=', 'done')]).mapped('quantity'))

            closing_out = sum(move_line.search([('product_id', '=', product.id),
                                                ('location_id', '=', self.bull_station_id.warehouse_id.lot_stock_id.id),
                                                ('date', '<=', date_to),
                                                ('state', '=', 'done')]).mapped('quantity'))

            closing_qty = closing_in - closing_out

            product_dict = {
                'product_id': product.id,
                'product_name': product.display_name,
                'opening_qty': opening_qty,
                'receive_from_lab': receive_from_lab_qty,
                'receive_from_other_bs': total_receive_from_other_bull_station,
                'total_return': total_return,
                'total_adjustment': total_adjustment_qty,
                'distribution_qty': total_distribution_to_asc,
                'distribution_to_other_bs': distribution_to_other_bull_station_qty,
                'qc_check': qc_check_qty,
                'ncp': ncp_qty,
                'closing': closing_qty
            }

            report_data.append(product_dict)

        return {'report_data': report_data}

    def download_excel_action(self):
        report = self.env.ref("sales_requisition.supply_chain_wizard_report_xlxs_action")
        data = self._get_detailed_report_data()
        action = report.report_action(self, data)
        action.update({'close_on_report_download': True})
        return action
