from odoo import models, fields, api


class RoadmapDist(models.Model):
    _inherit = 'misl.roadmap'

    district_ids = fields.One2many('misl.district', 'roadmap_id', string='districts')
    district_count = fields.Integer('Number of District', compute='_compute_district_count')

    @api.depends('district_ids')
    def _compute_district_count(self):
        for rec in self:
            rec.district_count = len(rec.district_ids.ids)


class District(models.Model):
    _name = 'misl.district'
    _description = 'District configuration in roadmap_conf'

    name = fields.Char(required=True)
    region_id = fields.Many2one('misl.region', string='Region', required=True)
    rsm_id = fields.Many2one('hr.employee',related='region_id.rsm_id', string='RSM')
    roadmap_id = fields.Many2one('misl.roadmap', related='region_id.roadmap_id', string='Roadmap',store=True)
    zone_id = fields.Many2one('misl.zone', string='Zone',related='region_id.zone_id', store=True)
    zsm_id = fields.Many2one('hr.employee', related='zone_id.zsm_id', string='ZSM',store=True)
    # division_id = fields.Many2one('misl.division', string='Division')
