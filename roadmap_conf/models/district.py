from odoo import models, fields, api


class RoadmapDist(models.Model):
    _inherit = 'misl.roadmap'

    district_ids = fields.One2many('misl.district', 'roadmap_id', string='districts', tracking=True)
    district_count = fields.Integer('Number of District', compute='_compute_district_count')

    @api.depends('district_ids')
    def _compute_district_count(self):
        for rec in self:
            rec.district_count = len(rec.district_ids.ids)


class District(models.Model):
    _name = 'misl.district'
    _description = 'District configuration in roadmap_conf'
    _inherit = ['mail.thread', 'mail.activity.mixin', 'image.mixin']

    name = fields.Char(required=True, tracking=True)
    region_id = fields.Many2one('misl.region', string='Region', required=True, tracking=True)
    rsm_id = fields.Many2one('hr.employee', related='region_id.rsm_id', string='RSM', tracking=True)
    roadmap_id = fields.Many2one('misl.roadmap', string='Roadmap', tracking=True)
    zone_id = fields.Many2one('misl.zone', string='Zone', tracking=True)
    zsm_id = fields.Many2one('hr.employee', related='zone_id.zsm_id', string='ZSM', store=True)
    # division_id = fields.Many2one('misl.division', string='Division')
    roadmap_domain = fields.Binary(string='Roadmap Domain', compute='_compute_roadmap_domain')
    region_domain = fields.Binary(string='Region Domain', compute='_compute_region_domain')

    @api.onchange('zone_id')
    def _onchange_zone_id(self):
        for rec in self:
            if rec.zone_id:
                if rec.roadmap_id:
                    rec.roadmap_id = False
                if rec.region_id:
                    rec.region_id = False

    @api.onchange('roadmap_id')
    def _onchange_roadmap_id(self):
        for rec in self:
            if rec.roadmap_id:
                if not rec.zone_id:
                    rec.zone_id = rec.roadmap_id.zone_id
                if not rec.roadmap_id:
                    rec.roadmap_id = False

    @api.onchange('region_id')
    def _onchange_region_id(self):
        for rec in self:
            if rec.region_id:
                if not rec.zone_id:
                    rec.zone_id = rec.region_id.zone_id
                if not rec.roadmap_id:
                    rec.roadmap_id = rec.region_id.roadmap_id

    @api.depends('zone_id')
    def _compute_roadmap_domain(self):
        for rec in self:
            if not rec.zone_id:
                rec.roadmap_domain = []
            else:
                rec.roadmap_domain = [('zone_id', '=', rec.zone_id.id)]

    @api.depends('zone_id', 'roadmap_id')
    def _compute_region_domain(self):
        for rec in self:
            rec.region_domain = []
            if rec.zone_id:
                rec.region_domain.append(('zone_id', '=', rec.zone_id.id))
            if rec.roadmap_id:
                rec.region_domain.append(('roadmap_id', '=', rec.roadmap_id.id))
