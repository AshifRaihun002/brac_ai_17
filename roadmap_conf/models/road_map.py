# -*- coding: utf-8 -*-

from odoo import models, fields, api


class InheritAnimalProfile(models.Model):
    _inherit = 'animal.profile'

    roadmap_id = fields.Many2one('misl.roadmap', string='Roadmap', required=False)
    roadmap_start_date = fields.Date(string='Roadmap Start Date', default=fields.Date.today())
    roadmap_end_date = fields.Date(string='Roadmap End Date')

    def unlink(self):
        for record in self:
            record.roadmap_end_date = fields.Date.today()
        return super(InheritAnimalProfile, self).unlink()


class RoadmapConf(models.Model):
    _name = 'misl.roadmap'
    _description = 'Roadmap configuration for brac Ai'

    name = fields.Char(string='Name', required=True)
    code = fields.Char(string='Roadmap Code', required=True, copy=False, readonly=True, index=True, default='New',
                       store=True)

    zone_id = fields.Many2one('misl.zone', string='Zone')
    region_ids = fields.One2many('misl.region', 'roadmap_id', domain="""[('zone_id','=',zone_id)]""", string='Regions')
    district_ids = fields.One2many('misl.district', 'roadmap_id', string='Districts')
    division_ids = fields.One2many('misl.division', 'roadmap_id', string='Division')

    zsm_id = fields.Many2one('hr.employee', string='ZSM', related='zone_id.zsm_id', store=True)

    bull_information_ids = fields.One2many('animal.profile', 'roadmap_id', string='Bull Information')
    total_semen_straw = fields.Integer(string='Total Semen Straw', compute='_compute_total_semen_straw', store=True)

    @api.model
    def create(self, vals):
        if vals.get('code', 'New') == 'New':
            vals['code'] = self.env['ir.sequence'].next_by_code('misl.roadmap.sequence') or 'New'
        return super(RoadmapConf, self).create(vals)

    @api.depends('zone_id')
    def _compute_zsm_id(self):
        for record in self:
            record.zsm_id = record.zone_id.zsm_id if record.zone_id else False

    @api.depends('region_ids')
    def _compute_rsm_ids(self):
        for record in self:
            record.rsm_ids = record.region_ids.mapped('rsm_id')

    # @api.depends('asc_ids_ids')
    # def _compute_asm_ids(self):
    #     for record in self:
    #         record.asm_ids = record.asc_ids_ids.mapped('asm_id')

    @api.depends('bull_information_ids')
    def _compute_total_semen_straw(self):
        for record in self:
            record.total_semen_straw = sum(line.production_lot_id.product_qty for line in record.bull_information_ids)
#     zone relationship computed
#     region_ids relationship computed
#     asc_ids relationship  computed
#     bull_ids relationship
#     asm_ids relationship
#     rsm_ids relationship
#     zsm_id relationship
