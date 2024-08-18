from odoo import models, fields, api


class District(models.Model):
    _name = 'misl.union'
    _description = 'Union configuration in roadmap_conf'

    name = fields.Char(required=True, String='Union')
    # region_id = fields.Many2one('misl.region', string='Region', required=True)
    thana_id = fields.Many2one('misl.thana', string='Thana', required=True)
    district_id = fields.Many2one('misl.district', string='District', required=True)
    roadmap_id = fields.Many2one('misl.roadmap', string='Roadmap', required=False)

    @api.depends('thana_id')
    def _calculate_district(self):
        if self.thana_id:
            self.district_id = self.thana_id.district_id
            self.roadmap_id = self.thana_id.district_id.roadmap_id
