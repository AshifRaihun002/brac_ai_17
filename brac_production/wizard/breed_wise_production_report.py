from odoo import models, fields, api
from odoo.exceptions import ValidationError
from collections import defaultdict
from datetime import datetime, timedelta
import copy


class BreedwiseProductionReportWizard(models.TransientModel):
    _name = 'breed.wise.production.report.wizard'
    _description = 'Breed wise Production Wizard'

    from_date = fields.Date(string='From Date', required=True)
    to_date = fields.Date(string='To Date', required=True)
    breed_ids = fields.Many2many('animal.breed', string='Breeds')
    report_type = fields.Selection(
        [('monthly', 'Monthly'), ('daily', 'Daily')],
        string='Report Type',
        default='monthly',
        required=True,
        help='Select whether to generate the report based on months or days'
    )
    type = fields.Selection([('bull', 'Bull'), ('breed', 'Breed')], string='Type', default='bull', required=True)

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
                day_name = current_date.strftime('%Y-%m-%d')
                date_ranges[day_name] = (current_date, current_date)
                current_date += timedelta(days=1)

        return date_ranges

    def action_fetch_data(self):
        # Get the date ranges based on the report type (monthly or daily)
        date_ranges = self._get_date_ranges(self.from_date, self.to_date)
        from_datetime = datetime.combine(self.from_date, datetime.min.time())
        to_datetime = datetime.combine(self.to_date, datetime.max.time())

        # Define the domain for searching records
        domain = [
            ('date_finished', '>=', from_datetime),
            ('date_finished', '<=', to_datetime),
            ('production_type', '=', 'semen_straw'),
            ('state', '=', 'done')
        ]

        if self.breed_ids:
            domain.append(('breed_id', 'in', self.breed_ids.ids))

        # Fetch production records matching the domain
        mrp_production_obj = self.env['mrp.production'].sudo()
        production_ids = mrp_production_obj.search(domain)

        # Initialize the data template for bulls and month totals
        bull_data_template = {}
        # monthly_totals = {period.lower(): 0 for period, _ in date_ranges.items()}   # To store the totals for each month
        for period, (start_date, end_date) in date_ranges.items():
            period = period.lower()
            bull_data_template[period] = 0

        # Collect data for each bull and update the dictionary based on the periods (daily/monthly)
        row_datas = {}
        for production in production_ids:
            if self.type == 'bull':
                if not production.animal_id.id:
                    continue
                if production.animal_id.id not in row_datas:
                    row_datas[production.animal_id.id] = copy.deepcopy(bull_data_template)
                    row_datas[production.animal_id.id].update(
                        {
                            'bull_name': production.animal_id.name,
                            'animal_name': production.animal_id.animal_name,
                            'bull_id': production.animal_id.id,
                            'breed_type': production.breed_id.name,
                            'blood_precentage': production.animal_id.blood_percentage_id.name,
                            'roadmap': production.animal_id.roadmap_id.name if production.animal_id.roadmap_id.id else 'N/A',
                        }
                    )

            else:
                if not production.breed_id.id:
                    continue
                if production.breed_id.id not in row_datas:
                    row_datas[production.breed_id.id] = copy.deepcopy(bull_data_template)
                    row_datas[production.breed_id.id].update(
                        {
                            'breed_name': production.breed_id.name,
                            'breed_id': production.breed_id.id,
                        }
                    )

            # Update production quantities for each period and accumulate month totals
            for period, (start_date, end_date) in date_ranges.items():
                start_datetime = datetime.combine(start_date, datetime.min.time())
                end_datetime = datetime.combine(end_date, datetime.max.time())
                if start_datetime <= production.date_finished <= end_datetime:
                    period = period.lower()
                    qty = production.product_qty
                    if self.type == 'bull':
                        row_datas[production.animal_id.id][period] += qty
                    else:
                        row_datas[production.breed_id.id][period] += qty
                    # monthly_totals[period] += qty  # Accumulate monthly totals

        # for period in monthly_totals:
        #     if monthly_totals[period] == 0:
        #         monthly_totals[period] = 0
        return {
            'row_datas': row_datas,
            'month_data': date_ranges.items(),
            # 'monthly_totals': monthly_totals  # Add monthly totals to the result
        }

    def preview_pdf_report(self, report_type: str = "qweb-html"):
        # bull wise: report preview
        if self.type == 'bull' and (self.report_type == 'monthly' or self.report_type == 'daily'):
            report = self.env.ref("brac_production.action_report_bull_production")
            report.sudo().write({"report_type": report_type})
            return report.report_action(self)

        # breed wise: report preview
        elif self.type == 'breed' and (self.report_type == 'monthly' or self.report_type == 'daily'):
            report = self.env.ref("brac_production.action_report_breed_production")
            report.sudo().write({"report_type": report_type})
            return report.report_action(self)

    def print_pdf_report(self):
        # bull wise: report print
        if self.type == 'bull' and (self.report_type == 'monthly' or self.report_type == 'daily'):
            report = self.env.ref("brac_production.action_report_bull_production")
            report.sudo().write({"report_type": "qweb-pdf"})
            data = self.action_fetch_data()
            # return report.report_action(self, data=data)
            return report.report_action(self)

        elif self.type == 'breed' and (self.report_type == 'monthly' or self.report_type == 'daily'):
            report = self.env.ref("brac_production.action_report_breed_production")
            report.sudo().write({"report_type": "qweb-pdf"})
            data = self.action_fetch_data()
            # return report.report_action(self, data=data)
            return report.report_action(self)

    # xl-report : breed wise(monthly+daily)
    def print_xl_breed_report(self):
        if self.type == 'breed' and (self.report_type == 'monthly' or self.report_type == 'daily'):
            report = self.env.ref("brac_production.action_xl_breed_production_report")
            data = self.action_fetch_data()
            action = report.report_action(self, data)
            action.update({'close_on_report_download': True})
            return action

        elif self.type == 'bull' and (self.report_type == 'monthly' or self.report_type == 'daily'):
            report = self.env.ref("brac_production.action_xl_bull_production_report")
            data = self.action_fetch_data()
            action = report.report_action(self, data)
            action.update({'close_on_report_download': True})
            return action

