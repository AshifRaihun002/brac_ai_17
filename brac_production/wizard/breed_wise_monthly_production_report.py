from odoo import fields, models, api
from odoo.exceptions import ValidationError
from datetime import datetime, timedelta


class BreedReport(models.Model):
    _name = 'breed.monthly.stock.report.wizard'
    _description = 'Breed Wise Monthly Report Wizard'

    from_date = fields.Date(string='Date From', required=True)
    to_date = fields.Date(string="To Date", required=True)
    product_ids = fields.Many2many('product.product', string='Products')
    bull_station_id = fields.Many2one('bull.station', string='Bull Station')

    def _get_detailed_report_data(self):
        report_data = {}
        date_from = datetime.combine(self.from_date, datetime.min.time())
        date_to = datetime.combine(self.to_date, datetime.max.time())
        if self.from_date > self.to_date:
            raise ValidationError('The From Date must be earlier than the To Date.')

        lab_location = self.bull_station_id.warehouse_id.lab_location_id
        production_location = self.env['stock.location'].sudo().search([('usage', '=', 'production')], limit=1)

        if self.product_ids:
            products = self.env['product.product'].sudo().search([('id', 'in', self.product_ids.ids)])
        else:
            products = self.env['product.product'].sudo().search([('is_eligible_jss', '=', True)])

        months_in_range = self._get_months_in_range(date_from, date_to)
        month_names = [month for month, (s, e) in months_in_range.items()]
        move_line = self.env['stock.move.line'].sudo()

        for product in products:
            if product.display_name not in report_data:
                report_data[product.display_name] = {}
                for month, (start, end) in months_in_range.items():
                    if month not in report_data[product.display_name]:
                        report_data[product.display_name][month] = 0
                    manufacture_moves = move_line.search([('product_id', '=', product.id),
                                                          ('location_dest_id', '=', lab_location.id),
                                                          ('date', '>=', start),
                                                          ('date', '<=', end), ('state', '=', 'done'),
                                                          ('location_id', '=', production_location.id)])

                    report_data[product.display_name][month] = sum(manufacture_moves.mapped('quantity'))
        return {'report_data': report_data, 'month_names': month_names}

    def _get_months_in_range(self, start_date, end_date):
        """Get the months between the start_date and end_date."""
        months = {}
        current_date = start_date.replace(day=1)
        while current_date <= end_date:
            month_name = f"{current_date.strftime('%B').lower()}-{current_date.year}"  # Get full month name in lowercase
            next_month = (current_date.month % 12) + 1
            year = current_date.year if current_date.month != 12 else current_date.year + 1
            start_of_next_month = datetime(year, next_month, 1)
            months[month_name] = (current_date-timedelta(hours=6), min(end_date-timedelta(hours=6), start_of_next_month-timedelta(hours=6)))
            current_date = start_of_next_month
        return months

    def download_excel_action(self):
        report = self.env.ref("brac_production.action_breed_monthly_excel_xlxs")
        data = self._get_detailed_report_data()
        action = report.report_action(self, data)
        action.update({'close_on_report_download': True})
        return action
