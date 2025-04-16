from odoo import models, fields, api, _


class CalveSummaryReportWizard(models.TransientModel):
    _name = 'calve.summary.report.wizard'
    _description = 'Calve Summary Report Wizard'

    breed_ids = fields.Many2many('animal.breed', string='Select Breeds')
    bull_station_id = fields.Many2one('bull.station', string='Bull Station')

    def get_detailed_report_data(self):
        report_list = []

        if not self.breed_ids:
            breeds = self.env['animal.breed'].search([])
        else:
            breeds = self.breed_ids

        for breed in breeds:
            animals = self.env['animal.profile'].search([('breed_id', '=', breed.id), ('animal_type', 'in', ('calf', 'calf_male', 'calf_female')), ('bull_station_id', '=', self.bull_station_id.id)])

            blood_levels = animals.mapped('blood_percentage_id.name')
            blood_levels_str = ", ".join(blood_levels) if blood_levels else 'N/A'

            bull_count = len(animals.filtered(lambda a: a.gender == 'male'))
            heifer_count = len(animals.filtered(lambda a: a.gender == 'female'))

            bull_0_3_count = len(animals.filtered(lambda a: a.gender == 'male' and 0 <= a.age <= 0.3))
            heifer_0_3_count = len(animals.filtered(lambda a: a.gender == 'female' and 0 <= a.age <= 0.3))

            bull_3_9_count = len(animals.filtered(lambda a: a.gender == 'male' and 0.3 < a.age <= 0.9))
            heifer_3_9_count = len(animals.filtered(lambda a: a.gender == 'female' and 0.3 < a.age <= 0.9))

            bull_9_above_count = len(animals.filtered(lambda a: a.gender == 'male' and a.age > 0.9))
            heifer_9_above_count = len(animals.filtered(lambda a: a.gender == 'female' and a.age > 0.9))

            report_data = {
                'breed': breed.name,
                'blood_level': blood_levels_str,
                'bull_count': bull_count,
                'heifer_count': heifer_count,
                'bull_0_3_count': bull_0_3_count,
                'heifer_0_3_count': heifer_0_3_count,
                'bull_3_9_count': bull_3_9_count,
                'heifer_3_9_count': heifer_3_9_count,
                'bull_9_above_count': bull_9_above_count,
                'heifer_9_above_count': heifer_9_above_count,
            }

            report_list.append(report_data)

        return report_list

    def preview_pdf(self, report_type: str = "qweb-html"):
        report = self.env.ref("brac_animal_profile.action_report_calve_report_summary")
        report.sudo().write({"report_type": report_type})

        return report.report_action(self)

    def print_pdf(self):
        report = self.env.ref("brac_animal_profile.action_report_calve_report_summary")
        report.sudo().write({"report_type": "qweb-pdf"})

        return report.report_action(self)
