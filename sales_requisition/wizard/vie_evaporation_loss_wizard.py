from odoo import models, fields, api, _
from datetime import datetime


class VieEvaporationLossWizard(models.TransientModel):
    _name = 'vie.evaporation.loss.wizard'
    _description = 'VIE Evaporation Loss Wizard'

    from_date = fields.Date(string='Date From', required=True)
    to_date = fields.Date(string="To Date", required=True)
    location_id = fields.Many2one('stock.location', string="VIE Location", required=True,
                                  domain="[('is_vie_location', '=', True)]")

    def _get_detailed_report_data(self):
        report_data = []
        date_from = datetime.combine(self.from_date, datetime.min.time())
        date_to = datetime.combine(self.to_date, datetime.max.time())

        product = self.env['product.product'].sudo().search([('is_ln2_product', '=', True)], limit=1)

        opening_qty = product.with_context(to_date=date_from, location=self.location_id.id).qty_available

        move_line = self.env['stock.move.line'].sudo()

        da_locations = self.env['stock.location'].sudo().search([('is_da_location', '=', True)])
        asc_locations = self.env['stock.location'].sudo().search([('is_asc_location', '=', True)])
        bull_stations = self.env['bull.station'].sudo().search([])
        bs_warehouses = bull_stations.mapped('warehouse_id')
        lab_locations = bs_warehouses.mapped('lab_location_id')
        supply_chain_locations = bs_warehouses.mapped('lot_stock_id')

        received_qty = sum(move_line.search(
            [('product_id', '=', product.id), ('location_dest_id', '=', self.location_id.id),
             ('date', '>=', date_from), ('date', '<=', date_to), ('state', '=', 'done')]).mapped('quantity'))

        distribution_to_asc = sum(move_line.search(
            [('product_id', '=', product.id), ('location_id', '=', self.location_id.id),
             ('location_dest_id', 'in', asc_locations.ids),
             ('date', '>=', date_from), ('date', '<=', date_to), ('state', '=', 'done')]).mapped('quantity'))

        distribution_to_da = sum(move_line.search(
            [('product_id', '=', product.id), ('location_id', '=', self.location_id.id),
             ('location_dest_id', 'in', da_locations.ids),
             ('date', '>=', date_from), ('date', '<=', date_to), ('state', '=', 'done')]).mapped('quantity'))

        return_asc_qty = sum(move_line.search(
            [('product_id', '=', product.id), ('location_id', 'in', asc_locations.ids),
             ('location_dest_id', '=', self.location_id.id),
             ('date', '>=', date_from), ('date', '<=', date_to), ('state', '=', 'done')]).mapped('quantity'))

        return_da_qty = sum(move_line.search(
            [('product_id', '=', product.id), ('location_id', 'in', da_locations.ids),
             ('location_dest_id', '=', self.location_id.id),
             ('date', '>=', date_from), ('date', '<=', date_to), ('state', '=', 'done')]).mapped('quantity'))

        total_distribution_to_asc = distribution_to_asc + distribution_to_da - return_asc_qty - return_da_qty

        distribution_to_bull_stations = sum(move_line.search(
            [('product_id', '=', product.id), ('location_id', '=', self.location_id.id),
             ('location_dest_id.warehouse_id', 'in', bs_warehouses.ids), ('date', '<=', date_to),
             ('date', '>=', date_from), ('state', '=', 'done')]).mapped('quantity'))

        distribution_to_labs = sum(move_line.search(
            [('product_id', '=', product.id), ('location_id', '=', self.location_id.id),
             ('location_dest_id', 'in', lab_locations.ids), ('date', '<=', date_to),
             ('date', '>=', date_from), ('state', '=', 'done')]).mapped('quantity'))

        distribution_to_supply_chain = sum(move_line.search(
            [('product_id', '=', product.id), ('location_id', '=', self.location_id.id),
             ('location_dest_id', 'in', supply_chain_locations.ids), ('date', '<=', date_to),
             ('date', '>=', date_from), ('state', '=', 'done')]).mapped('quantity'))

        evaporation_loss = self.env['evaporation.loss'].sudo().search(
            [('product_id', '=', product.id), ('date', '<=', date_to), ('date', '>=', date_from),
             ('location_id', '=', self.location_id.id), ('is_evaporation_loss_done', '=', True)])

        evaporation_loss_qty = sum(evaporation_loss.mapped('evaporation_loss'))
        evp_loss_percentage = sum(evaporation_loss.mapped('evaporation_loss_percentage'))
        length = len(evaporation_loss)

        try:
            evaporation_loss_percentage = evp_loss_percentage / length
        except ZeroDivisionError:
            evaporation_loss_percentage = 0

        product_dict = {
            'product_id': product.id,
            'product_name': product.display_name,
            'opening_qty': opening_qty,
            'received_qty': received_qty,
            'distribution_to_asc': total_distribution_to_asc,
            'distribution_to_labs': distribution_to_labs,
            'distribution_to_supply_chain': distribution_to_supply_chain,
            'evaporation_loss_qty': evaporation_loss_qty,
            'evaporation_loss_percentage': round(evaporation_loss_percentage, 2)
        }

        report_data.append(product_dict)

        return {'report_data': report_data}

    def download_excel_action(self):
        report = self.env.ref("sales_requisition.vie_evaporation_loss_report_xlxs_action")
        data = self._get_detailed_report_data()
        action = report.report_action(self, data)
        action.update({'close_on_report_download': True})
        return action

