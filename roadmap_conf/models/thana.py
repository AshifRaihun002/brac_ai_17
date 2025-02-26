from odoo import models, fields, api


class RoadmapThana(models.Model):
    _inherit = 'misl.roadmap'

    thana_ids = fields.One2many('misl.thana', 'roadmap_id', string='districts')
    thana_count = fields.Integer('Number of Upazila', compute='_compute_upazila_count')

    @api.depends('thana_ids')
    def _compute_upazila_count(self):
        for rec in self:
            rec.thana_count = len(rec.thana_ids.ids)


class District(models.Model):
    _name = 'misl.thana'
    _inherit = ['mail.thread', 'mail.activity.mixin', 'image.mixin']
    _description = 'Thana or Upazila configuration in roadmap_conf'

    name = fields.Char(required=True, string='Upazila', tracking=True)
    # region_id = fields.Many2one('misl.region', string='Region', required=True)
    district_id = fields.Many2one('misl.district', string='District', required=True, tracking=True)
    region_id = fields.Many2one('misl.region', string='Region', related='district_id.region_id', store=True, tracking=True)
    rsm_id = fields.Many2one('hr.employee', string='RSM', related='region_id.rsm_id', store=True, tracking=True)
    roadmap_id = fields.Many2one('misl.roadmap', string='Roadmap', related='region_id.roadmap_id', store=True,
                                 required=False, tracking=True)
    zone_id = fields.Many2one('misl.zone', string='Zone', related='region_id.zone_id', store=True, tracking=True)
    zsm_id = fields.Many2one('hr.employee', related='zone_id.zsm_id', string='ZSM', store=True)
    # division_id = fields.Many2one('misl.division', string='Division', related='district_id.division_id', store=True)
