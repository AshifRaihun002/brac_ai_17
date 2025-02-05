from odoo import api, fields, models, _

class BreedingAnimalStatusWizard(models.TransientModel):
    _name = 'breeding.animal.status.wizard'

    breed_ids = fields.Many2many('animal.breed', string='Select Breeds')
    bull_station_id = fields.Many2one('bull.station', string='Bull Station')

    def get_detailed_report_data(self):
        report_list = []

        if not self.breed_ids:
            breeds = self.env['animal.breed'].search([])
        else:
            breeds = self.breed_ids

        sl_no = 0
        total_certified = 0
        total_trial = 0
        total_quarantine = 0

        for breed in breeds:
            sl_no += 1
            domain = [
                ('breed_id', '=', breed.id),
                ('animal_type', '=', 'bull')
            ]
            if self.bull_station_id:
                domain.append(('bull_station_id', '=', self.bull_station_id.id))

            # animals = self.env['animal.profile'].sudo().search(domain)

            certified_count = self.env['animal.profile'].sudo().search_count(domain + [('state', '=', 'production')])
            trial_count = self.env['animal.profile'].sudo().search_count(domain + [('state', '=', 'trial')])
            quarantine_count = self.env['animal.profile'].sudo().search_count(domain + [('state', '=', 'quarantine')])

            row_total = certified_count + trial_count + quarantine_count

            total_certified += certified_count
            total_trial += trial_count
            total_quarantine += quarantine_count

            report_list.append({
                'sl_no': sl_no,
                'breed_name': breed.name,
                'certified_amount': certified_count,
                'trial_amount': trial_count,
                'quarantine_amount': quarantine_count,
                'row_total': row_total,
            })

        grand_total = total_certified + total_trial + total_quarantine
        report_list.append({
            'sl_no': 'Total',
            'breed_name': 'Grand Total',
            'certified_amount': total_certified,
            'trial_amount': total_trial,
            'quarantine_amount': total_quarantine,
            'row_total': grand_total,
        })

        return {
            'report_list': report_list
        }

    def preview_pdf(self, report_type: str = "qweb-html"):
        report = self.env.ref("brac_animal_profile.action_report_breeding_status_animal_report")
        report.sudo().write({"report_type": report_type})

        return report.report_action(self)

    def print_pdf(self):
        report = self.env.ref("brac_animal_profile.action_report_breeding_status_animal_report")
        report.sudo().write({"report_type": "qweb-pdf"})

        return report.report_action(self)

    def print_excel_breeding_status_animal_report(self):
        report = self.env.ref('brac_animal_profile.action_xl_report_breeding_status_animal_report')
        data = self.get_detailed_report_data()
        action = report.report_action(self, data)
        action.update({'close_on_report_download': True})
        return action