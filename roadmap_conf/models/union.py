from odoo import models, fields, api


class Union(models.Model):
    _name = 'misl.union'
    _description = 'Union configuration in roadmap_conf'

    name = fields.Char(required=True, string='Union')
    # region_id = fields.Many2one('misl.region', string='Region', required=True)
    thana_id = fields.Many2one('misl.thana', string='Thana/Upazila', required=True)
    district_id = fields.Many2one('misl.district', related='thana_id.district_id', store=True, string='District')
    region_id = fields.Many2one('misl.region', related='district_id.region_id', store=True, string='Region')
    zone_id = fields.Many2one('misl.zone', related='region_id.zone_id', store=True, string='Zone')
    roadmap_id = fields.Many2one('misl.roadmap', related='thana_id.roadmap_id', string='Roadmap', store=True,
                                 required=False)
