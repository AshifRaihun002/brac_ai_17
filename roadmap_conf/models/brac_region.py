from odoo import models, fields, api


class RoadmapReg(models.Model):
    _inherit = 'misl.roadmap'

    region_ids = fields.One2many('misl.region', 'roadmap_id', string='regions')
    region_count = fields.Integer('Number of Region', compute='_compute_region_count')

    @api.depends('region_ids')
    def _compute_region_count(self):
        for rec in self:
            rec.region_count = len(rec.region_ids.ids)
class BracRegion(models.Model):
    _name = 'misl.region'
    _description = 'Region configuration in roadmap_conf'

    name = fields.Char(required=True)
    rsm_id = fields.Many2one('hr.employee', string='RSM', required=True)
    roadmap_id = fields.Many2one('misl.roadmap', string='Roadmap', required=False)
    zone_id = fields.Many2one('misl.zone',related='roadmap_id.zone_id', string='Zone',store=True)
    zsm_id = fields.Many2one('hr.employee', related='zone_id.zsm_id', string='ZSM',store=True)
