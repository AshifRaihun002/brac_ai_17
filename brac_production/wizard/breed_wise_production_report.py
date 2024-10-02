from odoo import models, fields, api
from odoo.exceptions import ValidationError
from collections import defaultdict
from datetime import datetime, timedelta


class BreedwiseProductionReportWizard(models.TransientModel):
    _name = 'breed.wise.production.report.wizard'
    _description = 'Breed wise Production Wizard'

    from_date = fields.Date(string='From Date', required=True)
    to_date = fields.Date(string='To Date', required=True)
    breed_type = fields.Many2many('animal.breed', string='Breeds')

    def _action_fetch_data(self):
        all_months = self._get_months_in_range(self.from_date, self.to_date)
        domain = [
            ('date_order', '>=', self.from_date),
            ('date_order', '<=', self.to_date),
            ('state', 'in', ['done'])
        ]

        if self.breed_type:
            domain.append(('breed_id', 'in', self.breed_type.ids))
        mrp_production_obj = self.env['mrp.production'].sudo()
        production_ids = mrp_production_obj.search(domain)

        bull_data_template = {}
        for month, (start_date, end_date) in all_months.items():
            month = month.lower()
            bull_data_template[month] = 0
        row_datas = {}
        for production in production_ids:
            if production.animal_id not in row_datas:
                row_datas[production.animal_id] = bull_data_template
                row_datas[production.animal_id].update(
                    {
                        'bull_name': production.animal_id.name,
                        'breed_type': production.breed_id.name,
                        'blood_precentage': production.animal_id.blood_percentage_id.name,
                        'roadmap': production.roadmap_id.name,
                    }
                )
            for month, (start_date, end_date) in all_months.items():
                if start_date <= production.date_finished <= end_date:
                    month = month.lower()
                    row_datas[production.animal_id][month] += production.product_qty

        return row_datas

    def _get_months_in_range(self, start_date, end_date):
        """Get the months between the start_date and end_date."""
        months = {}
        current_date = start_date.replace(day=1)
        while current_date <= end_date:
            month_name = current_date.strftime('%B').lower()  # Get full month name in lowercase
            next_month = (current_date.month % 12) + 1
            year = current_date.year if current_date.month != 12 else current_date.year + 1
            start_of_next_month = datetime(year, next_month, 1).date()
            months[month_name] = (current_date, min(end_date, start_of_next_month - timedelta(days=1)))
            current_date = start_of_next_month
        return months
