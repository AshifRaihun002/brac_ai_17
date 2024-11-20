from odoo import api, fields, models


class QuarantineReportWizard(models.TransientModel):
    _name = 'quarantine.report.wizard'

    bull_station_id = fields.Many2one('bull.station', string="Bull Station", required=True)
    animal_ids = fields.Many2many('animal.profile', string="Animals", help='Select animals for which you'
                                                                           ' want to see the quarantine reports')

    def get_detailed_report_data(self):
        quarantine_animal_list = []

        for animal in self.animal_ids:
            quarantine_animal_dict = {
                'id': animal.id,
                'animal_id': animal.name,
                'animal_name': animal.animal_name,
                'date_of_quarantine_start': animal.quarantine_start_date,
                'quarantine_shed': animal.quarantine_shed_id.display_name,
                'date_of_quarantine_end': animal.quarantine_end_date,
                'breed': animal.breed_id.display_name,
                'dob': animal.date_of_birth,
                'body_weight': self.env['body.weight'].sudo().search(
                    [('animal_id', '=', animal.id), ('stage', '=', 'quarantine')], limit=1, order='date desc').body_weight,
                'height': animal.quarantine_height,
                'rearing_start_date': animal.rearing_start_date,
                'transfer_to_regular_shed_date': animal.transfer_to_regular_shed_date,
                'transfer_regular_shed': animal.transfer_regular_shed_id.display_name,
                'checked_by': self.env.user.name,
                'remarks': animal.quarantine_remarks
            }

            quarantine_animal_list.append(quarantine_animal_dict)

        return quarantine_animal_list

    def preview_pdf(self, report_type: str = "qweb-html"):
        report = self.env.ref("brac_animal_profile.action_report_custom_quarantine")
        report.sudo().write({"report_type": report_type})

        return report.report_action(self)

    def print_pdf(self):
        report = self.env.ref("brac_animal_profile.action_report_custom_quarantine")
        report.sudo().write({"report_type": "qweb-pdf"})

        return report.report_action(self)
