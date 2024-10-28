from odoo import models, fields, api


class District(models.Model):
    _name = 'misl.thana'
    _description = 'Thana or Upozilla configuration in roadmap_conf'

    name = fields.Char(required=True, string='Thana/Upozilla')
    # region_id = fields.Many2one('misl.region', string='Region', required=True)
    district_id = fields.Many2one('misl.district', string='District', required=True)
    region_id = fields.Many2one('misl.region', string='Region', related='district_id.region_id', store=True)

    # division_id = fields.Many2one('misl.division', string='Division', related='district_id.division_id', store=True)
    roadmap_id = fields.Many2one('misl.roadmap', string='Roadmap', related='district_id.roadmap_id', store=True,
                                 required=False)
