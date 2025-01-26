from odoo import models, fields, api, _
from datetime import datetime, timedelta


class LabStockReportWizard(models.TransientModel):
    _name = 'lab.stock.report.wizard'
    _description = 'Lab Stock Report Wizard'

    from_date = fields.Date(string='Date From', required=True)
    to_date = fields.Date(string="To Date", required=True)
    product_ids = fields.Many2many('product.product', string='Products')
    bull_station_id = fields.Many2one('bull.station', string='Bull Station')

    def _get_detailed_report_data(self):
        report_data = []
        date_from = datetime.combine(self.from_date, datetime.min.time())
        date_to = datetime.combine(self.to_date, datetime.max.time())
        lab_location = self.bull_station_id.warehouse_id.lab_location_id
        supply_chain_location = self.bull_station_id.warehouse_id.lot_stock_id
        production_location = self.env['stock.location'].sudo().search([('usage', '=', 'production')], limit=1)

        if self.product_ids:
            products = self.env['product.product'].sudo().search([('id', 'in', self.product_ids.ids)])
        else:
            products = self.env['product.product'].sudo().search([])

        for product in products:
            opening_qty = product.with_context(to_date=date_from,
                                               location=lab_location.id).qty_available

            move_line = self.env['stock.move.line'].sudo()

            manufacture_moves = move_line.search([('product_id', '=', product.id),
                                                  ('location_dest_id', '=', lab_location.id),
                                                  ('date', '>=', date_from),
                                                  ('date', '<=', date_to), ('state', '=', 'done'),
                                                  ('location_id', '=', production_location.id)])

            manufacture_qty = sum(manufacture_moves.mapped('quantity'))

            transfer_to_supply_chain_moves = move_line.search([('product_id', '=', product.id),
                                                               ('location_id', '=', lab_location.id),
                                                               ('date', '>=', date_from),
                                                               ('date', '<=', date_to), ('state', '=', 'done'),
                                                               ('location_dest_id', '=', supply_chain_location.id)])

            transfer_to_supply_chain_qty = sum(transfer_to_supply_chain_moves.mapped('quantity'))

            transfer_from_supply_chain_moves = move_line.search([('product_id', '=', product.id),
                                                                 ('location_id', '=', supply_chain_location.id),
                                                                 ('date', '>=', date_from),
                                                                 ('date', '<=', date_to), ('state', '=', 'done'),
                                                                 ('location_dest_id', '=', lab_location.id)])

            transfer_from_supply_chain_qty = sum(transfer_from_supply_chain_moves.mapped('quantity'))

            actual_transfer_to_supply_chain_qty = transfer_to_supply_chain_qty - transfer_from_supply_chain_qty

            closing_qty = opening_qty + manufacture_qty - actual_transfer_to_supply_chain_qty

            product_dict = {
                'product_id': product.id,
                'product_name': product.display_name,
                'opening_qty': opening_qty,
                'manufacture_qty': manufacture_qty,
                'actual_transfer_to_supply_chain_qty': actual_transfer_to_supply_chain_qty,
                'closing_qty': closing_qty
            }

            report_data.append(product_dict)

        return {'report_data': report_data}


    def download_excel_action(self):
        report = self.env.ref("brac_production.lab_stock_report_xlxs_action")
        data = self._get_detailed_report_data()
        action = report.report_action(self, data)
        action.update({'close_on_report_download': True})
        return action
