from odoo import api, models, fields
from datetime import datetime, time

class StrawUseReport(models.Model):
    _name = 'straw.use.report.wizard'
    from_date = fields.Date(string='From Date', required=True, default=fields.Date.today)
    to_date = fields.Date(string='To Date', required=True, default=fields.Date.today)
    company_id = fields.Many2one('res.company', string='Company', default=lambda self: self.env.company)


    def action_fetch_data(self):
        date_from = datetime.combine(self.from_date, time.min)
        date_to = datetime.combine(self.to_date, time.max)

        # Search for manufacturing orders in the given date range
        manufacturing_order_ids = self.env['mrp.production'].search([
            ('date_finished', '>=', date_from),  # Replace `date_finish` with `date_planned_finished`
            ('date_finished', '<=', date_to),
            ('state', '=', 'done'),
            # ('move_finished_ids.product_id.is_straw', '=', True)
        ])


        # Initialize report data
        report_data = []


        # Iterate through the quality checks and collect relevant information
        for record in manufacturing_order_ids.move_raw_ids:
            # if record.product_id.is_straw == True:

            if record.product_id.is_straw:

                to_consume = record.product_uom_qty
                qty = record.quantity
                uom = record.product_uom.name
                if manufacturing_order_ids[0]:
                      date_ended = manufacturing_order_ids[0].date_finished.date().strftime('%Y-%m-%d')
                else:
                      date_ended = None
                report_row = {
                    'to_consume':  to_consume,
                    'quantity':  qty,
                    'product_uom': uom,
                    'date_ended':  date_ended,
                    'product_id': record.product_id.name,
                }
                report_data.append(report_row)

        return report_data


    def preview_straw_use_report(self, report_type: str = "qweb-html"):
        report = self.env.ref("brac_production.action_straw_use")
        report.sudo().write({"report_type": report_type})
        return report.report_action(self)


    def print_straw_user_report(self):
        report = self.env.ref("brac_production.action_straw_use")
        report.sudo().write({"report_type": "qweb-pdf"})
        return report.report_action(self)
        # return report.report_action(self)