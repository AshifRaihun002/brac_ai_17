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
    _inherit = ['mail.thread', 'mail.activity.mixin', 'image.mixin']
    _description = 'Region configuration in roadmap_conf'

    name = fields.Char(required=True)
    rsm_id = fields.Many2one('hr.employee', string='RSM', required=True)
    roadmap_id = fields.Many2one('misl.roadmap', string='Roadmap', required=False)
    zone_id = fields.Many2one('misl.zone', string='Zone')
    zsm_id = fields.Many2one('hr.employee', related='zone_id.zsm_id', string='ZSM', store=True)
    roadmap_domain = fields.Binary(string='Roadmap Domain', compute='_compute_roadmap_domain')

    @api.onchange('roadmap_id')
    def _onchange_roadmap_id(self):
        if self.roadmap_id:
            if not self.zone_id:
                self.zone_id = self.roadmap_id.zone_id

    @api.onchange('zone_id')
    def _onchange_zone_id(self):
        for rec in self:
            if rec.roadmap_id:
                rec.roadmap_id = False

    @api.depends('zone_id')
    def _compute_roadmap_domain(self):
        for rec in self:
            if not rec.zone_id:
                rec.roadmap_domain = []
            else:
                rec.roadmap_domain = [('zone_id', '=', rec.zone_id.id)]
