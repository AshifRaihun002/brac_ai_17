from odoo import models, fields, api, _
from datetime import datetime

from odoo.exceptions import UserError


class DaEvaporationLossReport(models.TransientModel):
    _name = 'da.evaporation.loss.report'
    _description = 'Evaporation Loss Report'

    from_date = fields.Date(string='From Date', required=True)
    to_date = fields.Date(string="To Date", required=True)
    location_ids = fields.Many2many('stock.location', string="DA Locations", required=True,
                                    domain="[('is_da_location', '=', True)]")

    def _get_detailed_report_data(self):
        report_data = []
        date_from = datetime.combine(self.from_date, datetime.min.time())
        date_to = datetime.combine(self.to_date, datetime.max.time())

        product = self.env['product.product'].sudo().search([('is_ln2_product', '=', True)], limit=1)
        move_line = self.env['stock.move.line'].sudo()
        asc_locations = self.env['stock.location'].sudo().search([('is_asc_location', '=', True)])

        if not product:
            raise UserError(_("No LN2 product found!"))

        for location in self.location_ids:
            opening_in = sum(move_line.search([('product_id', '=', product.id),
                                               ('location_dest_id', '=', location.id),
                                               ('date', '<=', date_from),
                                               ('state', '=', 'done')]).mapped('quantity'))

            opening_out = sum(move_line.search([('product_id', '=', product.id),
                                                ('location_id', '=', location.id),
                                                ('date', '<=', date_from),
                                                ('state', '=', 'done')]).mapped('quantity'))

            opening_qty = opening_in - opening_out

            received_qty = sum(move_line.search(
                [('product_id', '=', product.id), ('location_dest_id', '=', location.id),
                 ('date', '>=', date_from), ('date', '<=', date_to), ('state', '=', 'done')]).mapped('quantity'))

            distribution_qty = sum(move_line.search(
                [('product_id', '=', product.id), ('location_id', '=', location.id), ('date', '>=', date_from),
                 ('date', '<=', date_to), ('location_dest_id', 'in', asc_locations.ids), ('state', '=', 'done')]).mapped('quantity'))

            closing_qty = opening_qty + received_qty - distribution_qty

            try:
                loss = (closing_qty / received_qty) * 100
            except ZeroDivisionError:
                loss = 0

            product_dict = {
                'product_name': product.display_name,
                'location_name': location.display_name,
                'opening_qty': opening_qty,
                'received_qty': received_qty,
                'distribution_qty': distribution_qty,
                'closing_qty': closing_qty,
                'loss': loss
            }

            report_data.append(product_dict)

        return {'report_data': report_data}


    def download_excel_action(self):
        report = self.env.ref("sales_requisition.evaporation_loss_report_da_xlxs_action")
        data = self._get_detailed_report_data()
        action = report.report_action(self, data)
        action.update({'close_on_report_download': True})
        return action



