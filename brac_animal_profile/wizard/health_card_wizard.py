from odoo import api, fields, models, _


class HealthCardWizard(models.TransientModel):
    _name = "health.card.wizard"
    _description = "Health Card Wizard"

    bull_station_id = fields.Many2one('bull.station', string="Bull Station", required=True)
    animal_ids = fields.Many2many('animal.profile', string="Select Bulls",
                                  help='Select bulls for which you want to see the health cards')

    def _get_detailed_report_data(self):
        report_data = {
            'vaccination': [],
            'deworming': []
        }

        vaccination_records = self.env['vaccination.schedule'].sudo().search([
            ('bull_station_id', '=', self.bull_station_id.id), ('animal_id', 'in', self.animal_ids.ids)
        ])

        for record in vaccination_records:
            report_data['vaccination'].append({
                'bull': record.animal_id.name if record.animal_id else '',
                'name': record.product_id.name if record.product_id else '',
                'date': record.date,
                'dose': record.doses,
            })

        deworming_records = self.env['deworming.schedule'].sudo().search([
            ('bull_station_id', '=', self.bull_station_id.id), ('animal_id', 'in', self.animal_ids.ids)
        ])

        for record in deworming_records:
            report_data['deworming'].append({
                'bull': record.animal_id.name if record.animal_id else '',
                'name': record.product_id.name if record.product_id else '',
                'date': record.date,
                'dose': record.doses,
            })

        return report_data

    def download_excel_action(self):
        report = self.env.ref("brac_animal_profile.health_card_xlxs_action")
        data = self._get_detailed_report_data()
        action = report.report_action(self, data)
        action.update({'close_on_report_download': True})
        return action

