from odoo import models, fields, api, _
from datetime import datetime


class SupplyChainEvaporationLossWizard(models.TransientModel):
    _name = 'supply.chain.evaporation.loss.wizard'
    _description = 'Supply Chain Evaporation Loss Wizard'

    from_date = fields.Date(string='Date From', required=True)
    to_date = fields.Date(string="To Date", required=True)
    bull_station_id = fields.Many2one('bull.station', string="Bull Station", required=True)

    def _get_detailed_report_data(self):
        report_data = []
        date_from = datetime.combine(self.from_date, datetime.min.time())
        date_to = datetime.combine(self.to_date, datetime.max.time())

        product = self.env['product.product'].sudo().search([('is_ln2_product', '=', True)], limit=1)

        opening_qty = product.with_context(to_date=date_from, location=self.bull_station_id.warehouse_id.lot_stock_id.id).qty_available

        move_line = self.env['stock.move.line'].sudo()

        da_locations = self.env['stock.location'].sudo().search([('is_da_location', '=', True)])
        asc_locations = self.env['stock.location'].sudo().search([('is_asc_location', '=', True)])
        vie_locations = self.env['stock.location'].sudo().search([('is_vie_location', '=', True)])
        this_warehouse = self.bull_station_id.warehouse_id
        this_bull_station = self.env['bull.station'].sudo().search([('warehouse_id', '=', this_warehouse.id)], limit=1)
        other_bull_station = self.env['bull.station'].sudo().search([('id', '!=', this_bull_station.id)], limit=1)
        other_bull_warehouse = other_bull_station.warehouse_id

        received_qty = sum(move_line.search(
            [('product_id', '=', product.id), ('location_dest_id', '=', this_warehouse.lot_stock_id.id),
             ('date', '>=', date_from), ('date', '<=', date_to), ('state', '=', 'done')]).mapped('quantity'))

        distribution_to_asc = sum(move_line.search(
            [('product_id', '=', product.id), ('location_id', '=', this_warehouse.lot_stock_id.id),
             ('location_dest_id', 'in', asc_locations.ids),
             ('date', '>=', date_from), ('date', '<=', date_to), ('state', '=', 'done')]).mapped('quantity'))

        distribution_to_da = sum(move_line.search(
            [('product_id', '=', product.id), ('location_id', '=', this_warehouse.lot_stock_id.id),
             ('location_dest_id', 'in', da_locations.ids),
             ('date', '>=', date_from), ('date', '<=', date_to), ('state', '=', 'done')]).mapped('quantity'))

        return_asc_qty = sum(move_line.search(
            [('product_id', '=', product.id), ('location_id', 'in', asc_locations.ids),
             ('location_dest_id', '=', this_warehouse.lot_stock_id.id),
             ('date', '>=', date_from), ('date', '<=', date_to), ('state', '=', 'done')]).mapped('quantity'))

        return_da_qty = sum(move_line.search(
            [('product_id', '=', product.id), ('location_id', 'in', da_locations.ids),
             ('location_dest_id', '=', this_warehouse.lot_stock_id.id),
             ('date', '>=', date_from), ('date', '<=', date_to), ('state', '=', 'done')]).mapped('quantity'))

        total_distribution_to_asc = distribution_to_asc + distribution_to_da - return_asc_qty - return_da_qty

        distribution_to_this_bull_station = sum(move_line.search(
            [('product_id', '=', product.id), ('location_id', '=', this_warehouse.lot_stock_id.id),
             ('location_dest_id.warehouse_id', '=', this_warehouse.id),
             ('date', '>=', date_from), ('date', '<=', date_to), ('state', '=', 'done')]).mapped('quantity'))

        distribution_to_other_bull_station = sum(move_line.search(
            [('product_id', '=', product.id), ('location_id', '=', this_warehouse.lot_stock_id.id),
             ('location_dest_id.warehouse_id', '=', other_bull_warehouse.id),
             ('date', '>=', date_from), ('date', '<=', date_to), ('state', '=', 'done')]).mapped('quantity'))

        return_this_bull_station_qty = sum(move_line.search(
            [('product_id', '=', product.id), ('location_id.warehouse_id', '=', this_warehouse.id),
             ('location_dest_id', '=', this_warehouse.lot_stock_id.id),
             ('date', '>=', date_from), ('date', '<=', date_to), ('state', '=', 'done')]).mapped('quantity'))

        return_other_bull_station_qty = sum(move_line.search(
            [('product_id', '=', product.id), ('location_id.warehouse_id', '=', other_bull_warehouse.id),
             ('location_dest_id', '=', this_warehouse.lot_stock_id.id),
             ('date', '>=', date_from), ('date', '<=', date_to), ('state', '=', 'done')]).mapped('quantity'))

        total_distribution_to_other_bull_station = distribution_to_other_bull_station - return_other_bull_station_qty
        total_distribution_to_this_bull_station = distribution_to_this_bull_station - return_this_bull_station_qty

        distribution_to_vie = sum(move_line.search(
            [('product_id', '=', product.id), ('location_id', '=', this_warehouse.lot_stock_id.id),
             ('location_dest_id', 'in', vie_locations.ids),
             ('date', '>=', date_from), ('date', '<=', date_to), ('state', '=', 'done')]).mapped('quantity'))

        evaporation_loss_qty = sum(self.env['evaporation.loss'].sudo().search(
            [('product_id', '=', product.id), ('date', '>=', date_from), ('date', '<=', date_to),
             ('location_id', '=', this_warehouse.lot_stock_id.id), ('is_evaporation_loss_done', '=', True)]).mapped('evaporation_loss'))


        product_dict = {
            'product_id': product.id,
            'product_name': product.name,
            'opening_qty': opening_qty,
            'received_qty': received_qty,
            'total_distribution_to_asc': total_distribution_to_asc,
            'total_distribution_to_this_bull_station': total_distribution_to_this_bull_station,
            'total_distribution_to_other_bull_station': total_distribution_to_other_bull_station,
            'distribution_to_vie': distribution_to_vie,
            'evaporation_loss_qty': evaporation_loss_qty
        }

        report_data.append(product_dict)

        return {'report_data': report_data}

    def download_excel_action(self):
        report = self.env.ref("sales_requisition.evaporation_loss_report_xlxs_action")
        data = self._get_detailed_report_data()
        action = report.report_action(self, data)
        action.update({'close_on_report_download': True})
        return action