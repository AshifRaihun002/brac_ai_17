from odoo import models, fields, api, _
from datetime import datetime, timedelta


class LabBullStockReportWizard(models.TransientModel):
    _name = 'lab.bull.stock.report.wizard'
    _description = 'Lab Bull wise Stock Report Wizard'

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

        move_line = self.env['stock.move.line'].sudo()

        for product in products:
            product_data = {
                'product_id': product.id,
                'product_name': product.display_name,
                'lots': []
            }

            lots = self.env['stock.lot'].sudo().search([('product_id', '=', product.id)])

            for lot in lots:
                lot_filter = [('lot_id', '=', lot.id)]

                inbound_moves = sum(
                    move_line.search(
                        [('product_id', '=', product.id),
                         ('date', '<=', date_from),
                         ('state', '=', 'done'),
                         ('location_dest_id', '=', lab_location.id)] + lot_filter
                    ).mapped('quantity')
                )

                outbound_moves = sum(
                    move_line.search(
                        [('product_id', '=', product.id),
                         ('date', '<=', date_from),
                         ('state', '=', 'done'),
                         ('location_id', '=', lab_location.id)] + lot_filter
                    ).mapped('quantity')
                )

                opening_qty = inbound_moves - outbound_moves

                manufacture_qty = sum(
                    move_line.search(
                        [('product_id', '=', product.id),
                         ('location_dest_id', '=', lab_location.id),
                         ('date', '>=', date_from),
                         ('date', '<=', date_to),
                         ('state', '=', 'done'),
                         ('location_id', '=', production_location.id)] + lot_filter
                    ).mapped('quantity')
                )

                transfer_to_supply_chain_qty = sum(
                    move_line.search(
                        [('product_id', '=', product.id),
                         ('location_id', '=', lab_location.id),
                         ('date', '>=', date_from),
                         ('date', '<=', date_to),
                         ('state', '=', 'done'),
                         ('location_dest_id', '=', supply_chain_location.id)] + lot_filter
                    ).mapped('quantity')
                )

                transfer_from_supply_chain_qty = sum(
                    move_line.search(
                        [('product_id', '=', product.id),
                         ('location_id', '=', supply_chain_location.id),
                         ('date', '>=', date_from),
                         ('date', '<=', date_to),
                         ('state', '=', 'done'),
                         ('location_dest_id', '=', lab_location.id)] + lot_filter
                    ).mapped('quantity')
                )

                actual_transfer_to_supply_chain_qty = transfer_to_supply_chain_qty - transfer_from_supply_chain_qty
                closing_qty = opening_qty + manufacture_qty - actual_transfer_to_supply_chain_qty

                lot_dict = {
                    'lot_id': lot.id,
                    'lot_name': lot.name,
                    'opening_qty': opening_qty,
                    'manufacture_qty': manufacture_qty,
                    'actual_transfer_to_supply_chain_qty': actual_transfer_to_supply_chain_qty,
                    'closing_qty': closing_qty
                }

                product_data['lots'].append(lot_dict)

            lot_less_filter = [('lot_id', '=', False)]
            inbound_moves = sum(
                move_line.search(
                    [('product_id', '=', product.id),
                     ('date', '<=', date_from),
                     ('state', '=', 'done'),
                     ('location_dest_id', '=', lab_location.id)] + lot_less_filter
                ).mapped('quantity')
            )
            outbound_moves = sum(
                move_line.search(
                    [('product_id', '=', product.id),
                     ('date', '<=', date_from),
                     ('state', '=', 'done'),
                     ('location_id', '=', lab_location.id)] + lot_less_filter
                ).mapped('quantity')
            )

            opening_qty = inbound_moves - outbound_moves

            manufacture_qty = sum(
                move_line.search(
                    [('product_id', '=', product.id),
                     ('location_dest_id', '=', lab_location.id),
                     ('date', '>=', date_from),
                     ('date', '<=', date_to),
                     ('state', '=', 'done'),
                     ('location_id', '=', production_location.id)] + lot_less_filter
                ).mapped('quantity')
            )

            transfer_to_supply_chain_qty = sum(
                move_line.search(
                    [('product_id', '=', product.id),
                     ('location_id', '=', lab_location.id),
                     ('date', '>=', date_from),
                     ('date', '<=', date_to),
                     ('state', '=', 'done'),
                     ('location_dest_id', '=', supply_chain_location.id)] + lot_less_filter
                ).mapped('quantity')
            )

            transfer_from_supply_chain_qty = sum(
                move_line.search(
                    [('product_id', '=', product.id),
                     ('location_id', '=', supply_chain_location.id),
                     ('date', '>=', date_from),
                     ('date', '<=', date_to),
                     ('state', '=', 'done'),
                     ('location_dest_id', '=', lab_location.id)] + lot_less_filter
                ).mapped('quantity')
            )

            actual_transfer_to_supply_chain_qty = transfer_to_supply_chain_qty - transfer_from_supply_chain_qty
            closing_qty = opening_qty + manufacture_qty - actual_transfer_to_supply_chain_qty

            if opening_qty or manufacture_qty or transfer_to_supply_chain_qty or transfer_from_supply_chain_qty:
                lot_dict = {
                    'lot_id': None,
                    'lot_name': _('No Lot'),
                    'opening_qty': opening_qty,
                    'manufacture_qty': manufacture_qty,
                    'actual_transfer_to_supply_chain_qty': actual_transfer_to_supply_chain_qty,
                    'closing_qty': closing_qty
                }
                product_data['lots'].append(lot_dict)

            report_data.append(product_data)

        return {'report_data': report_data}

    def download_excel_action(self):
        report = self.env.ref("brac_production.lab_bull_wise_stock_report_xlxs_action")
        data = self._get_detailed_report_data()
        action = report.report_action(self, data)
        action.update({'close_on_report_download': True})
        return action
