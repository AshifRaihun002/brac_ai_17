from odoo import models, fields, api, _
from odoo.exceptions import UserError


class BreedingAnimalInformationWizard(models.TransientModel):
    _name = "breeding.animal.information.wizard"
    _description = "Breeding Animal Information Wizard"

    bull_station_id = fields.Many2one('bull.station', string='Bull Station')
    animal_ids = fields.Many2many('animal.profile', string='Select Bulls')

    def _get_detailed_report_data(self):
        report_data = []
        domain = []

        if self.bull_station_id:
            domain.append(('bull_station_id', '=', self.bull_station_id.id))

        if self.animal_ids:
            domain.append(('id', 'in', self.animal_ids.ids))

        animals = self.env['animal.profile'].sudo().search(domain)

        sl_no = 0
        for animal in animals:
            sl_no += 1

            culling = self.env['animal.culling'].sudo().search(
                [('animal_id', '=', animal.id)],
                limit=1
            )

            report_data.append({
                'sl_no': sl_no,
                'bull_id': animal.name or '',
                'name': animal.animal_name or '',
                'breed': animal.breed_id.name or '',
                'blood': animal.blood_percentage_id.name or '',
                'dob': animal.date_of_birth.strftime('%d-%m-%Y') if animal.date_of_birth else '',
                'age': round(animal.age, 2),
                'purchase_date': animal.create_date.strftime('%d-%m-%Y') if animal.create_date else '',
                'culling_date': culling.death_date.strftime('%d-%m-%Y') if culling and culling.death_date else '',
                'culling_reason': culling.death_reason or culling.sale_reason or culling.disposal_reason or '',
                'disposal_date': culling.disposal_date.strftime('%d-%m-%Y') if culling and culling.disposal_date else '',
                'total_lifetime_semen_production': animal.lifetime_semen_production or 0.0,
            })

        return {
            'report_list': report_data
        }

    def download_excel_action(self):
        report = self.env.ref("brac_animal_profile.breeding_animal_information_xlxs_action")
        data = self._get_detailed_report_data()
        action = report.report_action(self, data)
        action.update({'close_on_report_download': True})
        return action

