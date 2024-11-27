from odoo import api, models, fields
from datetime import datetime, time

class StrawUseReport(models.Model):
    _name = 'straw.use.report.wizard'
    from_date = fields.Date(string='From Date', required=True, default=fields.Date.today)
    to_date = fields.Date(string='To Date', required=True, default=fields.Date.today)

    def action_fetch_data(self):
        # date_from = datetime.combine(self.from_date, time.min)
        # date_to = datetime.combine(self.to_date, time.max)
        # # Search for quality checks in the given date range
        # manufacuturing_orders = self.env['mrp.production'].search([
        #     ('date_finish', '>=', date_from),
        #     ('date_finish', '<=', date_to),
        #     ('state','=','done'),
        #     ('move_finished_ids.product_id.is_straw','=',True)
        # ])

        date_from = datetime.combine(self.from_date, time.min)
        date_to = datetime.combine(self.to_date, time.max)

        # Search for manufacturing orders in the given date range
        manufacturing_order_ids = self.env['mrp.production'].search([
            ('date_finished', '>=', date_from),  # Replace `date_finish` with `date_planned_finished`
            ('date_finished', '<=', date_to),
            ('state', '=', 'done'),
            ('move_finished_ids.product_id.is_straw', '=', True)
        ])


        # Initialize report data
        report_data = []

        # Iterate through the quality checks and collect relevant information
        for record in manufacturing_order_ids:
            date = record.move_finished_ids.control_date
            qty = record.move_finished_ids.product_uom_qty
            uom = record.move_finished_ids.product_uom
            report_row = {
                'date': date,
                'product_uom_qty': qty,
                'product_uom': uom,
            }
            report_data.append(report_row)

        return report_data

    def preview_straw_use_report(self, report_type: str = "qweb-html"):
        report = self.env.ref("brac_production.action_straw_use")
        report.sudo().write({"report_type": report_type})
        data = self.action_fetch_data()
        return report.report_action(self, data=data)


    def print_straw_user_report(self):
        report = self.env.ref("brac_production.action_straw_use")
        report.sudo().write({"report_type": "qweb-pdf"})
        data = self.action_fetch_data()
        return report.report_action(self, data=data)
        # return report.report_action(self)