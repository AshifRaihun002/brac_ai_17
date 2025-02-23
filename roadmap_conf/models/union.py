from odoo import models, fields, api


class RoadmapUnion(models.Model):
    _inherit = 'misl.roadmap'

    union_ids = fields.One2many('misl.union', 'roadmap_id', string='districts')
    union_count = fields.Integer('Number of Union', compute='_compute_union_count')

    @api.depends('union_ids')
    def _compute_union_count(self):
        for rec in self:
            rec.union_count = len(rec.union_ids.ids)


class Union(models.Model):
    _name = 'misl.union'
    _inherit = ['mail.thread', 'mail.activity.mixin', 'image.mixin']
    _description = 'Union'

    name = fields.Char(required=True, string='Union')
    # region_id = fields.Many2one('misl.region', string='Region', required=True)
    thana_id = fields.Many2one('misl.thana', string='Upazila', required=True)
    district_id = fields.Many2one('misl.district', related='thana_id.district_id', store=True, string='District')
    region_id = fields.Many2one('misl.region', related='thana_id.region_id', store=True, string='Region')
    rsm_id = fields.Many2one('hr.employee', related='region_id.rsm_id', string='RSM')
    roadmap_id = fields.Many2one('misl.roadmap', related='region_id.roadmap_id', string='Roadmap', store=True,
                                 required=False)
    zone_id = fields.Many2one('misl.zone', related='region_id.zone_id', store=True, string='Zone')
    zsm_id = fields.Many2one('hr.employee', related='zone_id.zsm_id', string='ZSM', store=True)

