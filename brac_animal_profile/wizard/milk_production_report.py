from odoo import models, fields, api
from odoo.exceptions import ValidationError
from collections import defaultdict
from datetime import datetime, timedelta
import copy
import logging
_logger = logging.getLogger(__name__)


class MilkProductionReportWizard(models.TransientModel):
    _name = 'milk.production.report.wizard'
    _description = 'Milk Production Wizard'

    from_date = fields.Date(string='From Date', required=True)
    to_date = fields.Date(string='To Date', required=True)
    animal_ids = fields.Many2many('animal.profile', string="Animal ID")
    report_type = fields.Selection(
        [('monthly', 'Monthly'), ('daily', 'Daily')],
        string='Report Type',
        default='monthly',
        required=True,
        help='Select whether to generate the report based on months or days'
    )

    def _get_date_ranges(self, from_date, to_date):
        """
        Generate a dictionary of date ranges based on the selected report type.
        If report_type is 'monthly', it returns a range for each month.
        If report_type is 'daily', it returns a range for each day.
        """
        date_ranges = {}
        current_date = from_date

        if self.report_type == 'monthly':
            # Generate ranges for each month
            while current_date <= to_date:
                month_start = current_date.replace(day=1)
                month_end = (month_start + timedelta(days=32)).replace(day=1) - timedelta(days=1)
                month_name = month_start.strftime('%B')
                date_ranges[month_name] = (month_start, min(month_end, to_date))
                current_date = month_end + timedelta(days=1)

        elif self.report_type == 'daily':
            # Generate ranges for each day
            while current_date <= to_date:
                # day_name = current_date.strftime('%Y-%m-%d')
                day_name = current_date.strftime('%-d-%b-%y')
                date_ranges[day_name] = (current_date, current_date)
                current_date += timedelta(days=1)

        return date_ranges

    def action_fetch_data(self):
        # Get the date ranges based on the report type (monthly or daily)
        date_ranges = self._get_date_ranges(self.from_date, self.to_date)

        # Define the domain for searching records
        domain = [
            ('date', '>=', self.from_date),
            ('date', '<=', self.to_date),
        ]

        if self.animal_ids:
            domain.append(('animal_id', 'in', self.animal_ids.ids))

        milk_prod_sudo = self.env['milk.production.line'].sudo().search(domain)
        row_datas = {}

        animal_data_template = {}
        for period, (start_date, end_date) in date_ranges.items():
            if self.report_type == 'monthly':
                animal_data_template[period] = 0
            else:
                animal_data_template[f"{period}_morning"] = 0
                animal_data_template[f"{period}_noon"] = 0
                animal_data_template[f"{period}_evening"] = 0
                animal_data_template[f"{period}_total"] = 0

        for milk_prod in milk_prod_sudo:
            if milk_prod.animal_id.name not in row_datas:
                row_datas[milk_prod.animal_id.name] = copy.deepcopy(animal_data_template)
                row_datas[milk_prod.animal_id.name]['total'] = 0
            for period, (start_date, end_date) in date_ranges.items():
                if start_date <= milk_prod.date <= end_date:
                    if self.report_type == 'monthly':
                        row_datas[milk_prod.animal_id.name][period] += milk_prod.quantity
                        row_datas[milk_prod.animal_id.name]['total'] += milk_prod.quantity
                    else:
                        # Handle daily data
                        key = f"{period}_{milk_prod.period}"
                        if key not in row_datas[milk_prod.animal_id.name]:
                            _logger.warning(f"Unexpected key '{key}' for animal '{milk_prod.animal_id.name}'")
                            row_datas[milk_prod.animal_id.name][key] = 0  # Initialize if missing
                        row_datas[milk_prod.animal_id.name][key] += milk_prod.quantity
                        row_datas[milk_prod.animal_id.name][f"{period}_total"] += milk_prod.quantity

        return {
            'data': row_datas,
            'date_range': list(date_ranges.keys()),
            'report_type': self.report_type
        }

    def preview_report_data(self, report_type: str = 'qweb-html'):
        report = self.env.ref('brac_animal_profile.action_report_milk_production')
        report.sudo().write({"report_type": report_type})
        return report.report_action(self)

    def print_report_data(self):
        report = self.env.ref('brac_animal_profile.action_report_milk_production')
        report.sudo().write({"report_type": "qweb-pdf"})
        data = self.action_fetch_data()
        # return report.report_action(self, data=data)
        return report.report_action(self)

    def print_excel_milk_production_report(self):
        report = self.env.ref('brac_animal_profile.action_xl_report_milk_production')
        data = self.action_fetch_data()
        action = report.report_action(self, data=data)
        action.update({'close_on_report_download': True})
        return action