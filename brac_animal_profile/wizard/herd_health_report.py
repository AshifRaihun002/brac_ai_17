from odoo import models, fields, api
from datetime import datetime


class HerdHealthReportWizard(models.TransientModel):
    _name = 'herd.health.report.wizard'
    _description = 'Herd Health Report Wizard'

    bull_station_id = fields.Many2one('bull.station', string='Select Bull Station', required=True)
    date_from = fields.Date(string="Start Date", required=True, help="Select the starting date for the report.")
    date_to = fields.Date(string="End Date", required=True, help="Select the ending date for the report.")

    def get_detailed_report_data(self):
        report_list = []

        # Validate date range
        if self.date_from > self.date_to:
            raise ValueError("Start Date cannot be greater than End Date.")

        # Search for disease history records within the date range and for the selected Bull Station
        diseases = self.env['disease.history'].search([
            ('animal_id.bull_station_id', '=', self.bull_station_id.id),
            ('date_start', '>=', self.date_from),
            ('date_start', '<=', self.date_to)
        ])

        for disease in diseases:
            report_dict = {
                'id': disease.id,
                'animal_id': disease.animal_id.name,
                'animal_name': disease.animal_id.animal_name,
                'disease_name': disease.findings,
                'prognosis': disease.prognosis,
                'remarks': disease.remarks
            }

            report_list.append(report_dict)

        return report_list

    def preview_pdf(self, report_type: str = "qweb-html"):
        report = self.env.ref("brac_animal_profile.action_report_herd_health_report")
        report.sudo().write({"report_type": report_type})

        return report.report_action(self)

    def print_pdf(self):
        report = self.env.ref("brac_animal_profile.action_report_herd_health_report")
        report.sudo().write({"report_type": "qweb-pdf"})

        return report.report_action(self)
