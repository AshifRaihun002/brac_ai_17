from odoo import models, fields, api


class District(models.Model):
    _name = 'misl.thana'
    _description = 'Thana or Upozilla configuration in roadmap_conf'

    name = fields.Char(required=True, string='Thana/Upozilla')
    # region_id = fields.Many2one('misl.region', string='Region', required=True)
    district_id = fields.Many2one('misl.district', string='District', required=True)
    division_id = fields.Many2one('misl.division', string='Division')
    roadmap_id = fields.Many2one('misl.roadmap', string='Roadmap', required=False)

    @api.depends('district_id')
    def _calculate_district(self):
        if self.district_id:
            self.division_id = self.district_id.division_id
            self.roadmap_id = self.district_id.roadmap_id