from odoo import api, models, fields
from datetime import datetime, time


class StrawUseReport(models.Model):
    _name = 'straw.use.report.wizard'
    from_date = fields.Date(string='From Date', required=True, default=fields.Date.today)
    to_date = fields.Date(string='To Date', required=True, default=fields.Date.today)
    bull_station_id = fields.Many2one('bull.station', string='Bull Station')
    company_id = fields.Many2one('res.company', string='Company', default=lambda self: self.env.company)

    def action_fetch_data(self):
        report_data = []
        date_from = datetime.combine(self.from_date, datetime.min.time())
        date_to = datetime.combine(self.to_date, datetime.max.time())

        lab_location = self.bull_station_id.warehouse_id.lab_location_id
        products = self.env['product.product'].sudo().search([('is_straw', '=', True)])

        for product in products:
            move_line = self.env['stock.move.line'].sudo()

            consumption_moves = move_line.search(
                [('product_id', '=', product.id), ('date', '>=', date_from), ('date', '<=', date_to),
                 ('location_id', '=', lab_location.id), ('state', '=', 'done'),
                 ('location_dest_id.usage', '=', 'production')])

            consumption_qty = sum(consumption_moves.mapped('quantity'))

            report_dict = {
                'product_id': product.id,
                'product_name': product.display_name,
                'consumption_qty': consumption_qty
            }

            report_data.append(report_dict)

        return {'report_data': report_data}

    def download_excel_action(self):
        report = self.env.ref("brac_production.straw_use_report_xlxs_action")
        data = self.action_fetch_data()
        action = report.report_action(self, data)
        action.update({'close_on_report_download': True})
        return action
