from odoo import api, fields, models, _


class BMAnimalStatusReportWizard(models.TransientModel):
    _name = 'bull.mother.animal.status.wizard'

    breed_ids = fields.Many2many('animal.breed', string='Select Breeds')

    def get_detailed_report_data(self):
        report_list = []

        if not self.breed_ids:
            breeds = self.env['animal.breed'].search([])
        else:
            breeds = self.breed_ids

        # Iterate through each selected breed
        for breed in breeds:
            # Get animal profiles for the current breed
            animals = self.env['animal.profile'].sudo().search(
                [('breed_id', '=', breed.id), ('animal_type', '=', 'bull_mother')])

            blood_levels = animals.mapped('blood_percentage_id.name')
            blood_levels_str = ", ".join(blood_levels) if blood_levels else 'N/A'

            # Initialize counters for each status
            lactating_count = len(animals.filtered(lambda a: a.state == 'lactating'))
            pregnant_count = len(animals.filtered(lambda a: a.state == 'pregnant'))
            both_count = len(animals.filtered(lambda a: a.state == 'lactating' and a.state == 'pregnant'))
            dry_count = len(animals.filtered(lambda a: a.state == 'dry'))

            # Prepare a dictionary with the necessary data
            report_data = {
                'breed': breed.name,
                'blood_level': blood_levels_str,
                'lactating_count': lactating_count,
                'pregnant_count': pregnant_count,
                'both_count': both_count,
                'dry_count': dry_count,
            }

            # Append the prepared data to the report list
            report_list.append(report_data)

        return report_list

    def preview_pdf(self, report_type: str = "qweb-html"):
        report = self.env.ref("brac_animal_profile.action_report_bull_mother_herd_status_report")
        report.sudo().write({"report_type": report_type})

        return report.report_action(self)

    def print_pdf(self):
        report = self.env.ref("brac_animal_profile.action_report_bull_mother_herd_status_report")
        report.sudo().write({"report_type": "qweb-pdf"})

        return report.report_action(self)
